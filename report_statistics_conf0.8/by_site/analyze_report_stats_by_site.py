#!/usr/bin/env python3
"""Report-style statistics (>=0.8) aggregated by SITE (location), not by device.

Some devices were placed at the same site (~300 m apart). This script pools
detections from devices belonging to the same site before computing
presence/absence, richness, overlap, Jaccard and NMDS.

Site mapping source: Zurodnung_devices.xlsx (user-provided). Only the 13
devices present in analysis_conf0.5/new_data are included.

Run from anywhere:
    python3 report_statistics_conf0.8/by_site/analyze_report_stats_by_site.py
"""

from __future__ import annotations

import csv
import math
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import kruskal, norm, rankdata

OUT_DIR = Path(__file__).resolve().parent
BASE_DIR = OUT_DIR.parent
sys.path.insert(0, str(BASE_DIR / "analysis_conf0.5"))
from analyze_conf05 import EXCLUDED_SCIENTIFIC_NAMES, FOREST_TYPES  # noqa: E402

DATA_DIR = BASE_DIR / "analysis_conf0.5" / "new_data"
MIN_CONFIDENCE = 0.8

FOREST_LABELS = {
    "forest_type_i": "I (primary forest)",
    "forest_type_ii": "II (older secondary forest)",
    "forest_type_iii": "III (young secondary forest)",
}
FOREST_KEYS = [key for key, _ in FOREST_TYPES]

# Explicit site mapping (from Zurodnung_devices.xlsx). Devices at the same
# physical site are pooled into one analysis unit.
# 2MA05051 (LB01-A, La Bolsa, III) is a DIFFERENT site than LB02 (La Bolsa, I).
SITE_MAPPING = [
    # site_id, site_label, forest_type, [device_ids]
    ("site_lb02_la_bolsa_i", "La Bolsa LB02 (I)", "forest_type_i", ["2MA02704", "2MA05140"]),
    ("site_kammwald_i", "Kammwald RF2-A (I)", "forest_type_i", ["2MA03751"]),
    ("site_finca_alexis_i", "Finca Alexis OGF3-B (I)", "forest_type_i", ["2MA04879"]),
    ("site_finca_alderli_i", "Finca Alderli BR01-A (I)", "forest_type_i", ["2MA05072"]),
    ("site_san_miguel_ii", "San Miguel / Finca Marie BR02-B (II)", "forest_type_ii", ["2MA03752"]),
    ("site_finca_mondo_ii", "Finca Mondo VB03-B (II)", "forest_type_ii", ["2MA04892"]),
    ("site_oaf_b_ii", "Hinter Station Höhe Küche OAF-B (II)", "forest_type_ii", ["2MA05116"]),
    ("site_valle_mondo_ii", "Valle Mondo VB03-A (II)", "forest_type_ii", ["2MA05136"]),
    ("site_finca_antonio_iii", "Finca Antonio 22-A (III)", "forest_type_iii", ["2MA02811"]),
    ("site_lb01_la_bolsa_iii", "La Bolsa LB01-A (III)", "forest_type_iii", ["2MA05051"]),
    ("site_eldorado_iii", "Hasienda Eldorado FEL-A/B (III)", "forest_type_iii", ["2MA03552", "2MA05139"]),
]


def write_csv(filename: str, fieldnames: list[str], rows: list[dict]) -> None:
    with (OUT_DIR / filename).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def read_device(path: Path) -> list[tuple[str, str, float]]:
    kept = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            try:
                confidence = float(raw["Confidence"])
            except (TypeError, ValueError):
                continue
            if confidence < MIN_CONFIDENCE:
                continue
            scientific_name = (raw.get("Scientific name") or "").strip()
            if not scientific_name or scientific_name.lower() in EXCLUDED_SCIENTIFIC_NAMES:
                continue
            common_name = (raw.get("Common name") or "").strip()
            kept.append((scientific_name, common_name, confidence))
    return kept


def find_device_file(device_id: str, forest: str) -> Path:
    folder_name = dict(FOREST_TYPES)[forest]
    path = DATA_DIR / folder_name / f"{device_id}.csv"
    if not path.exists():
        raise SystemExit(f"Missing device file: {path}")
    return path


def load_sites() -> tuple[dict, dict]:
    sites: dict[str, dict] = {}
    common_names: dict[str, str] = {}
    mapping_rows = []
    for site_id, site_label, forest, devices in SITE_MAPPING:
        counts: Counter[str] = Counter()
        detections = 0
        for device_id in devices:
            for sci, common, _ in read_device(find_device_file(device_id, forest)):
                counts[sci] += 1
                detections += 1
                if common and not common_names.get(sci):
                    common_names[sci] = common
            mapping_rows.append({
                "site_id": site_id,
                "site_label": site_label,
                "forest_type": forest,
                "device_id": device_id,
            })
        sites[site_id] = {
            "label": site_label,
            "forest": forest,
            "devices": devices,
            "counts": counts,
            "species": set(counts),
            "detections": detections,
        }
    write_csv("site_device_mapping.csv", ["site_id", "site_label", "forest_type", "device_id"], mapping_rows)
    return sites, common_names


def dunn_test(groups: dict[str, list[float]]):
    labels = list(groups)
    values = [v for label in labels for v in groups[label]]
    ranks = rankdata(values, method="average")
    n = len(values)
    _, counts = np.unique(values, return_counts=True)
    tie_term = sum(int(c) ** 3 - int(c) for c in counts) / (12 * (n - 1))
    variance_base = n * (n + 1) / 12 - tie_term
    mean_ranks = {}
    pos = 0
    for label in labels:
        size = len(groups[label])
        mean_ranks[label] = float(np.mean(ranks[pos:pos + size]))
        pos += size
    results = []
    for a, b in combinations(labels, 2):
        se = math.sqrt(variance_base * (1 / len(groups[a]) + 1 / len(groups[b])))
        z = (mean_ranks[a] - mean_ranks[b]) / se
        results.append([a, b, z, 2 * norm.sf(abs(z))])
    adjusted = [0.0] * len(results)
    running = 0.0
    for rank, idx in enumerate(sorted(range(len(results)), key=lambda i: results[i][3])):
        running = max(running, (len(results) - rank) * results[idx][3])
        adjusted[idx] = min(1.0, running)
    return [(r, p) for r, p in zip(results, adjusted)]


def jaccard(a: set, b: set) -> tuple[int, int, float]:
    union = len(a | b)
    return (len(a & b), union, len(a & b) / union if union else 0.0)


def pava(values, weights):
    blocks = []
    for value, weight in zip(values, weights):
        blocks.append([float(value) * weight, float(weight)])
        while len(blocks) > 1 and (blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]):
            right = blocks.pop()
            left = blocks.pop()
            blocks.append([left[0] + right[0], left[1] + right[1]])
    fitted = []
    for total, weight in blocks:
        fitted.extend([total / weight] * int(weight))
    return fitted


def monotone_fit(delta: np.ndarray, distances: np.ndarray) -> np.ndarray:
    order = np.argsort(delta, kind="stable")
    sorted_delta = delta[order]
    sorted_dist = distances[order]
    unique, inverse, counts = np.unique(sorted_delta, return_inverse=True, return_counts=True)
    means = [float(sorted_dist[inverse == i].mean()) for i in range(len(unique))]
    fitted_unique = pava(means, counts)
    fitted = np.empty_like(distances)
    fitted[order] = np.asarray(fitted_unique, dtype=float)[inverse]
    return fitted


def nmds(dissimilarity: np.ndarray, n_starts: int = 30, max_iter: int = 500,
         tolerance: float = 1e-9, seed: int = 42):
    n = dissimilarity.shape[0]
    upper = np.triu_indices(n, 1)
    delta = dissimilarity[upper]
    centering = np.eye(n) - np.ones((n, n)) / n
    gram = -0.5 * centering @ (dissimilarity**2) @ centering
    eigenvalues, eigenvectors = np.linalg.eigh(gram)
    top = np.argsort(eigenvalues)[::-1][:2]
    classical = eigenvectors[:, top] * np.sqrt(np.maximum(eigenvalues[top], 0.0))

    def normalise(config: np.ndarray) -> np.ndarray:
        config = config - config.mean(axis=0)
        diff = config[:, None, :] - config[None, :, :]
        squared = (diff**2).sum(axis=2)
        spread = np.sqrt(float(squared[upper].sum()) / len(upper))
        if spread > 1e-12:
            config = config / spread
        return config

    rng = np.random.default_rng(seed)
    best_x, best_stress = None, np.inf
    for start in range(n_starts):
        x = classical.copy() if start == 0 else classical + rng.normal(0, float(np.std(classical)) or 1.0, size=classical.shape)
        x = normalise(x)
        previous = np.inf
        for _ in range(max_iter):
            diff = x[:, None, :] - x[None, :, :]
            distances = np.sqrt((diff**2).sum(axis=2))
            np.fill_diagonal(distances, 0.0)
            fitted_vector = monotone_fit(delta, distances[upper])
            fitted = np.zeros((n, n))
            fitted[upper] = fitted_vector
            fitted = fitted + fitted.T
            ratio = np.zeros((n, n))
            nonzero = distances > 1e-12
            ratio[nonzero] = fitted[nonzero] / distances[nonzero]
            b_matrix = -ratio
            np.fill_diagonal(b_matrix, ratio.sum(axis=1))
            x_new = normalise((b_matrix @ x) / n)
            stress = math.sqrt(float(np.sum((distances[upper] - fitted_vector) ** 2)) / float(np.sum(distances[upper] ** 2)))
            if abs(previous - stress) < tolerance:
                x = x_new
                break
            x, previous = x_new, stress
        diff = x[:, None, :] - x[None, :, :]
        distances = np.sqrt((diff**2).sum(axis=2))
        fitted_vector = monotone_fit(delta, distances[upper])
        stress = math.sqrt(float(np.sum((distances[upper] - fitted_vector) ** 2)) / float(np.sum(distances[upper] ** 2)))
        if stress < best_stress:
            best_stress, best_x = stress, x.copy()
    covariance = best_x.T @ best_x
    _, eigenvectors = np.linalg.eigh(covariance)
    best_x = best_x @ eigenvectors
    for axis in range(2):
        if best_x[:, axis].mean() < 0:
            best_x[:, axis] *= -1
    return best_x, best_stress

def main() -> None:
    sites, common_names = load_sites()
    global_counts = Counter()
    forest_counts: dict[str, Counter] = {key: Counter() for key in FOREST_KEYS}
    for site in sites.values():
        global_counts.update(site["counts"])
        for sci, count in site["counts"].items():
            forest_counts[site["forest"]][sci] += count

    all_rows = []
    for rank, (sci, count) in enumerate(sorted(global_counts.items(), key=lambda item: (-item[1], item[0])), start=1):
        all_rows.append({
            "rank": rank,
            "scientific_name": sci,
            "common_name": common_names.get(sci, ""),
            "detections": count,
            "sites_present": sum(sci in st["species"] for st in sites.values()),
            **{f"detections_{key}": forest_counts[key][sci] for key in FOREST_KEYS},
        })
    write_csv("all_species_counts.csv", list(all_rows[0]), all_rows)
    write_csv("top15_species.csv", list(all_rows[0]), all_rows[:15])

    richness_rows = []
    by_forest: dict[str, list[int]] = {key: [] for key in FOREST_KEYS}
    for site_id, site in sorted(sites.items()):
        n_species = len(site["species"])
        richness_rows.append({
            "site_id": site_id,
            "site_label": site["label"],
            "forest_type": site["forest"],
            "forest_label": FOREST_LABELS[site["forest"]],
            "n_devices": len(site["devices"]),
            "devices": ";".join(site["devices"]),
            "detections": site["detections"],
            "species": n_species,
        })
        by_forest[site["forest"]].append(n_species)
    write_csv("species_richness_by_site.csv", list(richness_rows[0]), richness_rows)

    summary_rows = []
    for key in FOREST_KEYS:
        values = np.array(by_forest[key], dtype=float)
        summary_rows.append({
            "forest_type": key,
            "forest_label": FOREST_LABELS[key],
            "n_sites": len(values),
            "n_devices": sum(len(st["devices"]) for st in sites.values() if st["forest"] == key),
            "mean_species": round(float(values.mean()), 2),
            "sd_species": round(float(values.std(ddof=1)), 2) if len(values) > 1 else 0.0,
            "se_species": round(float(values.std(ddof=1) / math.sqrt(len(values))), 2) if len(values) > 1 else 0.0,
            "median_species": float(np.median(values)),
            "min_species": int(values.min()),
            "max_species": int(values.max()),
            "total_species_union": len(set().union(*(st["species"] for st in sites.values() if st["forest"] == key))),
        })
    write_csv("species_richness_summary.csv", list(summary_rows[0]), summary_rows)

    h_stat, h_p = kruskal(*(by_forest[key] for key in FOREST_KEYS))
    test_rows = [{
        "test": "Kruskal-Wallis",
        "comparison": "I vs II vs III",
        "statistic": round(float(h_stat), 4),
        "df": len(FOREST_KEYS) - 1,
        "p_value": round(float(h_p), 6),
        "p_holm": "",
        "significant_0.05": "yes" if h_p < 0.05 else "no",
    }]
    for (a, b, z, p), p_adj in dunn_test(by_forest):
        test_rows.append({
            "test": "Dunn post-hoc",
            "comparison": f"{a} vs {b}",
            "statistic": round(float(z), 4),
            "df": "",
            "p_value": round(float(p), 6),
            "p_holm": round(float(p_adj), 6),
            "significant_0.05": "yes" if p_adj < 0.05 else "no",
        })
    write_csv("statistical_tests.csv", list(test_rows[0]), test_rows)

    forest_species = {key: set().union(*(st["species"] for st in sites.values() if st["forest"] == key)) for key in FOREST_KEYS}
    statuses: dict[str, list[str]] = {}
    for sci in set().union(*forest_species.values()):
        present = [key for key in FOREST_KEYS if sci in forest_species[key]]
        if len(present) == len(FOREST_KEYS):
            status = "shared_all_three"
        elif len(present) == 1:
            status = f"exclusive_{present[0]}"
        else:
            status = "shared_" + "_and_".join(present)
        statuses.setdefault(status, []).append(sci)
    exclusive_rows = []
    for status, species in sorted(statuses.items()):
        for sci in sorted(species):
            exclusive_rows.append({"status": status, "scientific_name": sci, "common_name": common_names.get(sci, ""), "detections": global_counts[sci]})
    write_csv("exclusive_shared_species.csv", list(exclusive_rows[0]), exclusive_rows)

    overlap_rows = []
    for status in [
        "exclusive_forest_type_i", "exclusive_forest_type_ii", "exclusive_forest_type_iii",
        "shared_forest_type_i_and_forest_type_ii", "shared_forest_type_i_and_forest_type_iii",
        "shared_forest_type_ii_and_forest_type_iii", "shared_all_three",
    ]:
        overlap_rows.append({"metric": status, "species": len(statuses.get(status, []))})
    overlap_rows.append({"metric": "total_species", "species": len(global_counts)})
    write_csv("forest_overlap_summary.csv", ["metric", "species"], overlap_rows)

    forest_jaccard = []
    for a, b in combinations(FOREST_KEYS, 2):
        shared, union, similarity = jaccard(forest_species[a], forest_species[b])
        forest_jaccard.append({"forest_a": a, "forest_b": b, "shared_species": shared, "union_species": union,
                               "jaccard_similarity": round(similarity, 4), "jaccard_distance": round(1 - similarity, 4)})
    write_csv("forest_jaccard.csv", list(forest_jaccard[0]), forest_jaccard)

    site_ids = sorted(sites)
    dissimilarity = np.zeros((len(site_ids), len(site_ids)))
    station_rows = []
    for i, a in enumerate(site_ids):
        for j, b in enumerate(site_ids):
            if j <= i:
                continue
            shared, union, similarity = jaccard(sites[a]["species"], sites[b]["species"])
            distance = 1 - similarity
            dissimilarity[i, j] = dissimilarity[j, i] = distance
            station_rows.append({"site_a": a, "forest_a": sites[a]["forest"], "site_b": b, "forest_b": sites[b]["forest"],
                                 "shared_species": shared, "union_species": union,
                                 "jaccard_similarity": round(similarity, 4), "jaccard_distance": round(distance, 4)})
    write_csv("site_jaccard.csv", list(station_rows[0]), station_rows)

    coordinates, stress = nmds(dissimilarity)
    nmds_rows = []
    for i, site_id in enumerate(site_ids):
        nmds_rows.append({"site_id": site_id, "site_label": sites[site_id]["label"], "forest_type": sites[site_id]["forest"],
                          "forest_label": FOREST_LABELS[sites[site_id]["forest"]],
                          "n_devices": len(sites[site_id]["devices"]),
                          "nmds1": round(float(coordinates[i, 0]), 4), "nmds2": round(float(coordinates[i, 1]), 4)})
    write_csv("nmds_coordinates.csv", list(nmds_rows[0]), nmds_rows)
    write_csv("nmds_summary.csv", ["metric", "value"], [
        {"metric": "n_sites", "value": len(site_ids)},
        {"metric": "n_devices", "value": sum(len(s["devices"]) for s in sites.values())},
        {"metric": "stress_1", "value": round(float(stress), 4)},
        {"metric": "dissimilarity", "value": "Jaccard distance (1 - Jaccard index)"},
        {"metric": "dimensions", "value": 2},
    ])

    # Beta diversity (Baselga 2010)
    pair_rows = []
    for left, right in combinations(FOREST_KEYS, 2):
        shared = len(forest_species[left] & forest_species[right])
        only_a = len(forest_species[left] - forest_species[right])
        only_b = len(forest_species[right] - forest_species[left])
        sor = (only_a + only_b) / (2 * shared + only_a + only_b)
        sim = min(only_a, only_b) / (shared + min(only_a, only_b))
        sne = sor - sim
        pair_rows.append({"forest_a": left, "forest_b": right, "richness_a": len(forest_species[left]), "richness_b": len(forest_species[right]),
                          "shared_a": shared, "only_a_b": only_a, "only_b_c": only_b, "union": shared+only_a+only_b,
                          "beta_sor": round(sor, 6), "beta_sim_turnover": round(sim, 6), "beta_sne_nestedness": round(sne, 6),
                          "turnover_pct": round(sim/sor*100, 2) if sor else 0.0, "nestedness_pct": round(sne/sor*100, 2) if sor else 0.0})
    write_csv("beta_diversity_pairwise.csv", list(pair_rows[0]), pair_rows)
    s_total = len(set().union(*forest_species.values()))
    sum_si = sum(len(forest_species[k]) for k in FOREST_KEYS)
    pair_components = []
    for left, right in combinations(FOREST_KEYS, 2):
        ol = len(forest_species[left] - forest_species[right]); or_ = len(forest_species[right] - forest_species[left])
        pair_components.append((min(ol, or_), max(ol, or_)))
    sum_min = sum(mn for mn, _ in pair_components); sum_max = sum(mx for _, mx in pair_components)
    beta_sim_m = sum_min / (sum_si - s_total + sum_min)
    beta_sor_m = (sum_min + sum_max) / (2 * (sum_si - s_total) + sum_min + sum_max)
    beta_sne_m = beta_sor_m - beta_sim_m
    write_csv("beta_diversity_multiple.csv", ["metric", "value"], [
        {"metric":"n_sites_total","value":s_total},{"metric":"sum_richness_S_i","value":sum_si},
        {"metric":"beta_SOR_total","value":round(beta_sor_m,6)},{"metric":"beta_SIM_turnover","value":round(beta_sim_m,6)},
        {"metric":"beta_SNE_nestedness","value":round(beta_sne_m,6)},
        {"metric":"turnover_pct_of_SOR","value":round(beta_sim_m/beta_sor_m*100,2)},
        {"metric":"nestedness_pct_of_SOR","value":round(beta_sne_m/beta_sor_m*100,2)}])

    print(f"Sites: {len(sites)} (devices: {sum(len(s['devices']) for s in sites.values())}); detections >= {MIN_CONFIDENCE}: {sum(global_counts.values())}; species: {len(global_counts)}")
    for row in summary_rows:
        print(f"  {row['forest_type']}: {row['n_sites']} sites ({row['n_devices']} devices), mean {row['mean_species']} +/- {row['sd_species']} species, union {row['total_species_union']}")
    print(f"Kruskal-Wallis H={h_stat:.3f}, p={h_p:.4g}; NMDS stress-1={stress:.4f}")
    print(f"Wrote outputs to {OUT_DIR}")


if __name__ == "__main__":
    main()
