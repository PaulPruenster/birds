#!/usr/bin/env python3
"""Unique-forest-type and species-count analysis for the new data.

Input : analysis_conf0.5/new_data/Forest_Type_{I,II,III}/*.csv
Output: analysis_conf0.5/results_conf0.5/     (species lists, scientific + common name)
        analysis_conf0.5/results_conf0.5/summary_all.csv
        analysis_conf0.5/species_counts_conf0.5/

The input CSVs are already filtered to Confidence >= 0.5. Use
--min-confidence to apply a stricter threshold (e.g. 0.8) and
--results-dir/--counts-dir to write elsewhere.

Known non-bird false positives (mammals) are excluded from all outputs; their
raw detections remain in new_data/ and are documented in non_bird_detections/.

Standard library only (no pandas required).
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "new_data"

# Analysis key -> folder name in new_data/
FOREST_TYPES = [
    ("forest_type_i", "Forest_Type_I"),
    ("forest_type_ii", "Forest_Type_II"),
    ("forest_type_iii", "Forest_Type_III"),
]

# Non-avian BirdNET false positives (all mammals). Kept in the raw CSVs for
# reference but never included in species lists, counts or summaries.
EXCLUDED_SCIENTIFIC_NAMES = {
    "alouatta palliata",     # mantled howler monkey
    "canis latrans",         # coyote
    "cebus capucinus",       # Colombian white-throated capuchin
    "megaptera novaeangliae",  # humpback whale
    "potos flavus",          # kinkajou
}


def read_rows(folder, min_confidence):
    """Read every CSV in a forest folder, keeping rows >= min_confidence."""
    rows = []
    for path in sorted(folder.glob("*.csv")):
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for raw in csv.DictReader(handle):
                if float(raw["Confidence"]) < min_confidence:
                    continue
                scientific_name = (raw.get("Scientific name") or "").strip()
                if scientific_name.lower() in EXCLUDED_SCIENTIFIC_NAMES:
                    continue
                rows.append(
                    {
                        "common_name": (raw.get("Common name") or "").strip(),
                        "scientific_name": scientific_name,
                    }
                )
    return rows


def write_species_list(path, species, common_names):
    """Write a two-column CSV (scientific_name, common_name), sorted."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["scientific_name", "common_name"])
        for sci in sorted(species):
            writer.writerow([sci, common_names.get(sci, "")])


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=0.5,
        help="minimum Confidence to include (default: 0.5)",
    )
    parser.add_argument(
        "--results-dir",
        default="results",
        help="output folder for species lists and summary (default: results)",
    )
    parser.add_argument(
        "--counts-dir",
        default="species_counts_conf0.5",
        help="output folder for species counts (default: species_counts_conf0.5)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    min_confidence = args.min_confidence
    results_dir = BASE_DIR / args.results_dir
    counts_dir = BASE_DIR / args.counts_dir

    # ---- Load data -------------------------------------------------------
    forest_rows = {}
    for key, folder_name in FOREST_TYPES:
        folder = DATA_DIR / folder_name
        if not folder.is_dir():
            raise SystemExit(f"Missing data folder: {folder}")
        forest_rows[key] = read_rows(folder, min_confidence)
        print(f"{folder_name}: {len(forest_rows[key])} rows (>= {min_confidence})")

    # Common name per scientific name (verified 1:1 in this dataset).
    common_names = {}
    for rows in forest_rows.values():
        for row in rows:
            sci = row["scientific_name"]
            if not sci:
                continue
            name = row["common_name"]
            if sci in common_names and common_names[sci] != name:
                print(f"Warning: multiple common names for {sci}: "
                      f"{common_names[sci]!r} / {name!r}")
            common_names.setdefault(sci, name)

    forest_sets = {
        key: {row["scientific_name"] for row in rows if row["scientific_name"]}
        for key, rows in forest_rows.items()
    }

    results_dir.mkdir(parents=True, exist_ok=True)

    # ---- Species lists ---------------------------------------------------
    # All species per forest type
    for key, _ in FOREST_TYPES:
        write_species_list(
            results_dir / f"{key}_unique_birds.csv",
            forest_sets[key],
            common_names,
        )

    # Species exclusive to each forest type
    for key, _ in FOREST_TYPES:
        others = set().union(
            *(forest_sets[o] for o, _ in FOREST_TYPES if o != key)
        )
        write_species_list(
            results_dir / f"{key}_exclusive_birds.csv",
            forest_sets[key] - others,
            common_names,
        )

    # Species common to all forest types
    common_all = set.intersection(*forest_sets.values())
    write_species_list(
        results_dir / "common_to_all_forests.csv", common_all, common_names
    )

    # Species common to each pair of forest types
    pair_common = {}
    for i, (key_a, _) in enumerate(FOREST_TYPES):
        for key_b, _ in FOREST_TYPES[i + 1:]:
            pair_common[(key_a, key_b)] = forest_sets[key_a] & forest_sets[key_b]
            write_species_list(
                results_dir / f"common_in_{key_a}_and_{key_b}.csv",
                pair_common[(key_a, key_b)],
                common_names,
            )

    # ---- Big summary -----------------------------------------------------
    exclusive_sets = {
        key: forest_sets[key]
        - set().union(*(forest_sets[o] for o, _ in FOREST_TYPES if o != key))
        for key, _ in FOREST_TYPES
    }
    all_species = set().union(*forest_sets.values())
    in_two_or_more = set().union(*pair_common.values())

    summary_rows = []
    for key, _ in FOREST_TYPES:
        summary_rows.append(("unique_species", key, len(forest_sets[key])))
    for key, _ in FOREST_TYPES:
        summary_rows.append(("exclusive_species", key, len(exclusive_sets[key])))
    summary_rows.append(("common_species", "common_to_all_forests", len(common_all)))
    for (key_a, key_b), species in pair_common.items():
        summary_rows.append(
            ("common_species", f"common_in_{key_a}_and_{key_b}", len(species))
        )
    summary_rows.append(
        ("common_species", "species_in_at_least_two_forests", len(in_two_or_more))
    )
    summary_rows.append(("total_unique_species", "all_forests", len(all_species)))
    for key, rows in forest_rows.items():
        summary_rows.append(("detections", key, len(rows)))
    summary_rows.append(
        ("detections", "total", sum(len(rows) for rows in forest_rows.values()))
    )

    with (results_dir / "summary_all.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(["category", "metric", "count"])
        writer.writerows(summary_rows)

    print(f"\n{results_dir.name}/summary_all.csv:")
    for category, metric, count in summary_rows:
        print(f"  {category:22s} {metric:38s} {count}")

    # ---- Species occurrence counts --------------------------------------
    counts_dir.mkdir(parents=True, exist_ok=True)

    def count_rows(rows):
        counts = Counter()
        for row in rows:
            sci = row["scientific_name"]
            if sci:
                counts[sci] += 1
        return counts

    def write_counts(path, counts):
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["scientific_name", "common_name", "count"])
            for sci, n in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
                writer.writerow([sci, common_names.get(sci, ""), n])

    all_counts = count_rows(
        row for rows in forest_rows.values() for row in rows
    )
    write_counts(counts_dir / "species_counts_all_forests.csv", all_counts)
    print(
        f"\n{counts_dir.name}/species_counts_all_forests.csv: "
        f"{len(all_counts)} species, {sum(all_counts.values())} detections"
    )

    for key, _ in FOREST_TYPES:
        counts = count_rows(forest_rows[key])
        write_counts(counts_dir / f"species_counts_{key}.csv", counts)
        print(
            f"{counts_dir.name}/species_counts_{key}.csv: "
            f"{len(counts)} species, {sum(counts.values())} detections"
        )

    print("\nDone. Results are in:")
    print(f"  {results_dir}")
    print(f"  {counts_dir}")


if __name__ == "__main__":
    main()
