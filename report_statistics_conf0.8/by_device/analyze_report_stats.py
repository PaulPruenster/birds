#!/usr/bin/env python3
"""Reproduce the statistics of the PamLaGam2025+ report (31 Aug 2025) on the
analysis_conf0.5 data.

Report methodology (pp. 5-6):
  * BirdNET detections with Confidence >= 0.8 (>= 80 %)
  * presence/absence data per recording station (one CSV = one station)
  * species richness per station, Kruskal-Wallis + Dunn post-hoc
  * exclusive and shared species between forest types
  * Jaccard-based NMDS ordination of stations

This script uses the same confidence filter and the shared non-bird exclusion
list from analyze_conf05.py. The report additionally restricts species to the
eBird Costa Rica list; that external filter is not reproducible from this
repository and is therefore not applied (see README.md).

Run from anywhere:
    python3 report_statistics_conf0.8/by_device/analyze_report_stats.py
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
MIN_CONFIDENCE = 0.8  # report: >= 80 %

FOREST_LABELS = {
    "forest_type_i": "I (primary forest)",
    "forest_type_ii": "II (older secondary forest)",
    "forest_type_iii": "III (young secondary forest)",
}
FOREST_KEYS = [key for key, _ in FOREST_TYPES]


def write_csv(filename: str, fieldnames: list[str], rows: list[dict]) -> None:
    with (OUT_DIR / filename).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def read_station(path: Path) -> list[tuple[str, str, float]]:
    """Detections in one station CSV, same filter/exclusions as analyze_conf05."""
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


def load_stations() -> tuple[dict, dict]:
    stations: dict[str, dict] = {}
    common_names: dict[str, str] = {}
    for key, folder_name in FOREST_TYPES:
        folder = DATA_DIR / folder_name
        for path in sorted(folder.glob("*.csv")):
            station_id = path.stem
            if station_id in stations:
                raise SystemExit(f"Duplicate station id: {station_id}")
            detections = read_station(path)
            counts = Counter(sci for sci, _, _ in detections)
            for sci, common, _ in detections:
                if common and not common_names.get(sci):
                    common_names[sci] = common
            stations[station_id] = {
                "forest": key,
                "counts": counts,
                "species": set(counts),
                "detections": len(detections),
            }
    return stations, common_names


def dunn_test(groups: dict[str, list[float]]):
    """Dunn's pairwise post-hoc test on ranks, with Holm-adjusted p-values."""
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
        mean_ranks[label] = float(np.mean(ranks[pos : pos + size]))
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
    """Pool-adjacent-violators isotonic regression (weighted, increasing)."""
    blocks: list[list[float]] = []
    for value, weight in zip(values, weights):
        blocks.append([float(value) * weight, float(weight)])
        while len(blocks) > 1 and (
            blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]
        ):
            right = blocks.pop()
            left = blocks.pop()
            blocks.append([left[0] + right[0], left[1] + right[1]])
    fitted = []
    for total, weight in blocks:
        fitted.extend([total / weight] * int(weight))
    return fitted


def monotone_fit(delta: np.ndarray, distances: np.ndarray) -> np.ndarray:
    """Least-squares monotone fit of distances to dissimilarities (ties averaged)."""
    order = np.argsort(delta, kind="stable")
    sorted_delta = delta[order]
    sorted_dist = distances[order]
    unique, inverse, counts = np.unique(
        sorted_delta, return_inverse=True, return_counts=True
    )
    means = [float(sorted_dist[inverse == i].mean()) for i in range(len(unique))]
    fitted_unique = pava(means, counts)
    fitted = np.empty_like(distances)
    fitted[order] = np.asarray(fitted_unique, dtype=float)[inverse]
    return fitted


def nmds(dissimilarity: np.ndarray, n_starts: int = 30, max_iter: int = 500,
         tolerance: float = 1e-9, seed: int = 42):
    """Non-metric MDS (Kruskal stress-1) with SMACOF and multiple restarts."""
    n = dissimilarity.shape[0]
    upper = np.triu_indices(n, 1)
    delta = dissimilarity[upper]

    # Classical MDS as a deterministic starting configuration.
    centering = np.eye(n) - np.ones((n, n)) / n
    gram = -0.5 * centering @ (dissimilarity**2) @ centering
    eigenvalues, eigenvectors = np.linalg.eigh(gram)
    top = np.argsort(eigenvalues)[::-1][:2]
    classical = eigenvectors[:, top] * np.sqrt(np.maximum(eigenvalues[top], 0.0))

    def normalise(config: np.ndarray) -> np.ndarray:
        """Fix the scale (RMS inter-point distance = 1) to avoid degenerate NMDS."""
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
        if start == 0:
            x = classical.copy()
        else:
            scale = float(np.std(classical)) or 1.0
            x = classical + rng.normal(0, scale, size=classical.shape)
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

            stress = math.sqrt(
                float(np.sum((distances[upper] - fitted_vector) ** 2))
                / float(np.sum(distances[upper] ** 2))
            )
            if abs(previous - stress) < tolerance:
                x = x_new
                break
            x, previous = x_new, stress

        diff = x[:, None, :] - x[None, :, :]
        distances = np.sqrt((diff**2).sum(axis=2))
        fitted_vector = monotone_fit(delta, distances[upper])
        stress = math.sqrt(
            float(np.sum((distances[upper] - fitted_vector) ** 2))
            / float(np.sum(distances[upper] ** 2))
        )
        if stress < best_stress:
            best_stress, best_x = stress, x.copy()

    # Align axes with the directions of largest variance for stable output.
    covariance = best_x.T @ best_x
    _, eigenvectors = np.linalg.eigh(covariance)
    best_x = best_x @ eigenvectors
    for axis in range(2):
        if best_x[:, axis].mean() < 0:
            best_x[:, axis] *= -1
    return best_x, best_stress


def main() -> None:
    stations, common_names = load_stations()
    if not stations:
        raise SystemExit("No station data found")

    # ---- 1. Top species (report Tab. 1) ---------------------------------
    global_counts = Counter()
    forest_counts: dict[str, Counter] = {key: Counter() for key in FOREST_KEYS}
    for station in stations.values():
        global_counts.update(station["counts"])
        for sci, count in station["counts"].items():
            forest_counts[station["forest"]][sci] += count

    all_species_rows = []
    for rank, (sci, count) in enumerate(
        sorted(global_counts.items(), key=lambda item: (-item[1], item[0])), start=1
    ):
        all_species_rows.append({
            "rank": rank,
            "scientific_name": sci,
            "common_name": common_names.get(sci, ""),
            "detections": count,
            "stations_present": sum(sci in st["species"] for st in stations.values()),
            **{f"detections_{key}": forest_counts[key][sci] for key in FOREST_KEYS},
        })
    write_csv("all_species_counts.csv", list(all_species_rows[0]), all_species_rows)
    write_csv("top15_species.csv", list(all_species_rows[0]), all_species_rows[:15])

    # ---- 2. Richness per station and per forest type --------------------
    richness_rows = []
    by_forest: dict[str, list[int]] = {key: [] for key in FOREST_KEYS}
    for station_id, station in sorted(stations.items()):
        n_species = len(station["species"])
        richness_rows.append({
            "station": station_id,
            "forest_type": station["forest"],
            "forest_label": FOREST_LABELS[station["forest"]],
            "detections": station["detections"],
            "species": n_species,
        })
        by_forest[station["forest"]].append(n_species)
    write_csv("species_richness_by_station.csv", list(richness_rows[0]), richness_rows)

    summary_rows = []
    for key in FOREST_KEYS:
        values = np.array(by_forest[key], dtype=float)
        summary_rows.append({
            "forest_type": key,
            "forest_label": FOREST_LABELS[key],
            "n_stations": len(values),
            "mean_species": round(float(values.mean()), 2),
            "sd_species": round(float(values.std(ddof=1)), 2),
            "se_species": round(float(values.std(ddof=1) / math.sqrt(len(values))), 2),
            "median_species": float(np.median(values)),
            "min_species": int(values.min()),
            "max_species": int(values.max()),
            "total_species_union": len(set().union(
                *(st["species"] for st in stations.values() if st["forest"] == key)
            )),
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

    # ---- 3. Exclusive and shared species (report Venn diagram) ----------
    forest_species = {
        key: set().union(*(st["species"] for st in stations.values() if st["forest"] == key))
        for key in FOREST_KEYS
    }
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
            exclusive_rows.append({
                "status": status,
                "scientific_name": sci,
                "common_name": common_names.get(sci, ""),
                "detections": global_counts[sci],
            })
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

    # ---- 4. Jaccard similarity ------------------------------------------
    forest_jaccard = []
    for a, b in combinations(FOREST_KEYS, 2):
        shared, union, similarity = jaccard(forest_species[a], forest_species[b])
        forest_jaccard.append({
            "forest_a": a, "forest_b": b,
            "shared_species": shared, "union_species": union,
            "jaccard_similarity": round(similarity, 4),
            "jaccard_distance": round(1 - similarity, 4),
        })
    write_csv("forest_jaccard.csv", list(forest_jaccard[0]), forest_jaccard)

    station_ids = sorted(stations)
    dissimilarity = np.zeros((len(station_ids), len(station_ids)))
    station_jaccard = []
    for i, a in enumerate(station_ids):
        for j, b in enumerate(station_ids):
            if j <= i:
                continue
            shared, union, similarity = jaccard(
                stations[a]["species"], stations[b]["species"]
            )
            distance = 1 - similarity
            dissimilarity[i, j] = dissimilarity[j, i] = distance
            station_jaccard.append({
                "station_a": a, "forest_a": stations[a]["forest"],
                "station_b": b, "forest_b": stations[b]["forest"],
                "shared_species": shared, "union_species": union,
                "jaccard_similarity": round(similarity, 4),
                "jaccard_distance": round(distance, 4),
            })
    write_csv("station_jaccard.csv", list(station_jaccard[0]), station_jaccard)

    # ---- 5. NMDS ---------------------------------------------------------
    coordinates, stress = nmds(dissimilarity)
    nmds_rows = [{
        "station": station_ids[i],
        "forest_type": stations[station_ids[i]]["forest"],
        "forest_label": FOREST_LABELS[stations[station_ids[i]]["forest"]],
        "nmds1": round(float(coordinates[i, 0]), 4),
        "nmds2": round(float(coordinates[i, 1]), 4),
    } for i in range(len(station_ids))]
    write_csv("nmds_coordinates.csv", list(nmds_rows[0]), nmds_rows)
    write_csv("nmds_summary.csv", ["metric", "value"], [
        {"metric": "n_stations", "value": len(station_ids)},
        {"metric": "stress_1", "value": round(float(stress), 4)},
        {"metric": "dissimilarity", "value": "Jaccard distance (1 - Jaccard index)"},
        {"metric": "dimensions", "value": 2},
    ])

    # ---- Console summary -------------------------------------------------
    print(f"Stations: {len(station_ids)}; detections >= {MIN_CONFIDENCE}: "
          f"{sum(global_counts.values())}; species: {len(global_counts)}")
    for row in summary_rows:
        print(f"  {row['forest_type']}: {row['n_stations']} stations, "
              f"mean {row['mean_species']} +/- {row['sd_species']} species, "
              f"union {row['total_species_union']}")
    print(f"Kruskal-Wallis H={h_stat:.3f}, p={h_p:.4g}; NMDS stress-1={stress:.4f}")
    print(f"Wrote outputs to {OUT_DIR}")


if __name__ == "__main__":
    main()
