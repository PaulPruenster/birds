#!/usr/bin/env python3
"""Partition beta diversity into turnover and nestedness (Baselga 2010).

Uses presence/absence at forest-type level (union of stations per forest type),
based on the existing report_statistics_conf0.8 outputs (Confidence >= 0.8).

Formulas (Sørensen family, Baselga 2010, Global Ecology and Biogeography 19:134-143):
  a = shared species, b = species unique to site i, c = species unique to site j
  beta_SOR = (b + c) / (2a + b + c)            # total dissimilarity
  beta_SIM = min(b,c) / (a + min(b,c))          # turnover (Simpson)
  beta_SNE = beta_SOR - beta_SIM                # nestedness-resultant

Multiple-site extension (Baselga 2010):
  S_i = richness per site, S_T = total richness
  beta_SOR = (sum min(b_ij,b_ji) + sum max(b_ij,b_ji)) / (2*(sum S_i - S_T) + sum min + sum max)
  beta_SIM = sum min(b_ij,b_ji) / (sum S_i - S_T + sum min(b_ij,b_ji))
  beta_SNE = beta_SOR - beta_SIM

Run from anywhere:
    python3 report_statistics_conf0.8/by_device/beta_diversity.py
"""

from __future__ import annotations

import csv
from itertools import combinations
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FOREST_KEYS = ["forest_type_i", "forest_type_ii", "forest_type_iii"]
FOREST_LABELS = {
    "forest_type_i": "I (primary forest)",
    "forest_type_ii": "II (older secondary forest)",
    "forest_type_iii": "III (young secondary forest)",
}


def load_forest_sets() -> dict[str, set[str]]:
    sets = {key: set() for key in FOREST_KEYS}
    with (BASE_DIR / "exclusive_shared_species.csv").open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            status, sci = row["status"], row["scientific_name"]
            if status == "shared_all_three":
                for key in sets:
                    sets[key].add(sci)
            elif status.startswith("exclusive_forest_type_"):
                sets["forest_type_" + status.rsplit("_", 1)[1]].add(sci)
            elif status.startswith("shared_forest_type_"):
                for key in status.removeprefix("shared_").split("_and_"):
                    sets[key].add(sci)
    return sets


def pairwise(a_set: set[str], b_set: set[str]) -> dict[str, float]:
    shared = len(a_set & b_set)
    only_a = len(a_set - b_set)
    only_b = len(b_set - a_set)
    sor = (only_a + only_b) / (2 * shared + only_a + only_b)
    sim = min(only_a, only_b) / (shared + min(only_a, only_b))
    sne = sor - sim
    return {
        "shared_a": shared,
        "only_a_b": only_a,
        "only_b_c": only_b,
        "union": shared + only_a + only_b,
        "beta_sor": round(sor, 6),
        "beta_sim_turnover": round(sim, 6),
        "beta_sne_nestedness": round(sne, 6),
        "turnover_pct": round(sim / sor * 100, 2) if sor else 0.0,
        "nestedness_pct": round(sne / sor * 100, 2) if sor else 0.0,
    }


def main() -> None:
    sets = load_forest_sets()
    pair_rows = []
    for left, right in combinations(FOREST_KEYS, 2):
        row = {
            "forest_a": left,
            "forest_b": right,
            "label_a": FOREST_LABELS[left],
            "label_b": FOREST_LABELS[right],
            "richness_a": len(sets[left]),
            "richness_b": len(sets[right]),
        }
        row.update(pairwise(sets[left], sets[right]))
        pair_rows.append(row)

    with (BASE_DIR / "beta_diversity_pairwise.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(pair_rows[0]))
        writer.writeheader()
        writer.writerows(pair_rows)

    # Multiple-site (Baselga 2010)
    s_total = len(set().union(*sets.values()))
    sum_si = sum(len(sets[k]) for k in FOREST_KEYS)
    pair_components = []
    for left, right in combinations(FOREST_KEYS, 2):
        only_left = len(sets[left] - sets[right])
        only_right = len(sets[right] - sets[left])
        pair_components.append((min(only_left, only_right), max(only_left, only_right)))
    sum_min = sum(mn for mn, _ in pair_components)
    sum_max = sum(mx for _, mx in pair_components)
    beta_sim = sum_min / (sum_si - s_total + sum_min)
    beta_sor = (sum_min + sum_max) / (2 * (sum_si - s_total) + sum_min + sum_max)
    beta_sne = beta_sor - beta_sim
    multi_rows = [
        {"metric": "n_sites", "value": len(FOREST_KEYS)},
        {"metric": "total_richness_S_T", "value": s_total},
        {"metric": "sum_richness_S_i", "value": sum_si},
        {"metric": "beta_SOR_total", "value": round(beta_sor, 6)},
        {"metric": "beta_SIM_turnover", "value": round(beta_sim, 6)},
        {"metric": "beta_SNE_nestedness", "value": round(beta_sne, 6)},
        {"metric": "turnover_pct_of_SOR", "value": round(beta_sim / beta_sor * 100, 2)},
        {"metric": "nestedness_pct_of_SOR", "value": round(beta_sne / beta_sor * 100, 2)},
    ]
    with (BASE_DIR / "beta_diversity_multiple.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "value"])
        writer.writeheader()
        writer.writerows(multi_rows)

    print("Forest richness:", {k: len(v) for k, v in sets.items()})
    for row in pair_rows:
        print(f"{row['forest_a']} vs {row['forest_b']}: "
              f"SOR={row['beta_sor']:.4f} SIM={row['beta_sim_turnover']:.4f} "
              f"SNE={row['beta_sne_nestedness']:.4f} "
              f"(turnover {row['turnover_pct']}%, nestedness {row['nestedness_pct']}%)")
    print(f"Multiple-site: SOR={beta_sor:.4f} SIM={beta_sim:.4f} SNE={beta_sne:.4f}")
    print(f"Wrote {BASE_DIR / 'beta_diversity_pairwise.csv'}")
    print(f"Wrote {BASE_DIR / 'beta_diversity_multiple.csv'}")


if __name__ == "__main__":
    main()
