#!/usr/bin/env python3
"""Run the forest bird-community analysis on the BirdNET combined tables in datanew/.

This mirrors unique_forest_type/unique.py (species per forest type, species
exclusive to each forest, species shared by all forests) but reads the CSV
exports in datanew/foresttype_*/ and writes tidy result tables.

Only detections with Confidence > --threshold (default 0.8, as in the original
analysis) are used unless --all-confidence is given. Output goes to
results_datanew/ by default (or results_datanew_all_confidence with
--all-confidence).

Usage:
    python datanew_analysis.py
    python datanew_analysis.py --threshold 0.7
    python datanew_analysis.py --all-confidence
    python datanew_analysis.py --data-dir datanew --out-dir results_datanew
"""

from __future__ import annotations

import argparse
import csv
import gzip
import math
import re
import sys
from datetime import datetime
from pathlib import Path

SCI_KEYS = ("scientific name", "scientific_name", "scientific")
COMMON_KEYS = ("common name", "common_name", "common")
CONF_KEYS = ("confidence",)


def natural_key(value: str):
    """Sort strings like foresttype_2 before foresttype_10."""
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", value)]


def pick_column(header_map: dict[str, str], candidates: tuple[str, ...]) -> str | None:
    for candidate in candidates:
        if candidate in header_map:
            return header_map[candidate]
    return None


def _open_text(path: Path):
    if path.name.lower().endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8-sig", newline="")
    return path.open("r", encoding="utf-8-sig", newline="")


def read_file(path: Path, threshold: float | None):
    """Yield (scientific_name, common_name, confidence) for kept detections."""
    with _open_text(path) as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return

        header_map = {name.strip().lower(): name for name in reader.fieldnames if name}
        sci_col = pick_column(header_map, SCI_KEYS)
        common_col = pick_column(header_map, COMMON_KEYS)
        conf_col = pick_column(header_map, CONF_KEYS)
        if sci_col is None or conf_col is None:
            raise ValueError(
                f"Missing required columns in {path.name}: "
                f"need 'Scientific name' and 'Confidence' (found {reader.fieldnames})"
            )

        for row in reader:
            try:
                confidence = float(row.get(conf_col, ""))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(confidence):
                continue
            if threshold is not None and confidence <= threshold:
                continue

            scientific_name = (row.get(sci_col) or "").strip()
            if not scientific_name:
                continue
            common_name = (row.get(common_col) or "").strip() if common_col else ""
            yield scientific_name, common_name, confidence


def gather(data_dir: Path, threshold: float | None):
    forests = sorted(
        (folder for folder in data_dir.iterdir() if folder.is_dir()),
        key=lambda folder: natural_key(folder.name),
    )
    if not forests:
        raise SystemExit(f"No forest-type subfolders found in {data_dir}")

    # stats[forest][scientific_name] -> counters
    stats: dict[str, dict[str, dict]] = {folder.name: {} for folder in forests}
    file_rows: list[dict] = []

    for folder in forests:
        forest = folder.name
        by_name: dict[str, Path] = {}
        for path in [*folder.glob("*.csv"), *folder.glob("*.csv.gz")]:
            name = path.name.removesuffix(".gz")
            # Prefer .csv.gz when both exist (keeps repo lightweight).
            if name not in by_name or path.name.endswith(".csv.gz"):
                by_name[name] = path
        csv_files = sorted(by_name.values(), key=lambda path: natural_key(path.name.removesuffix(".gz")))
        print(f"Reading {forest}: {len(csv_files)} CSV file(s)", file=sys.stderr)

        for path in csv_files:
            kept_rows = 0
            species_in_file: set[str] = set()

            for scientific_name, common_name, confidence in read_file(path, threshold):
                kept_rows += 1
                species_in_file.add(scientific_name)

                record = stats[forest].setdefault(
                    scientific_name,
                    {
                        "common_name": common_name,
                        "detections": 0,
                        "confidence_sum": 0.0,
                        "confidence_min": confidence,
                        "confidence_max": confidence,
                        "files": set(),
                    },
                )
                if common_name and not record["common_name"]:
                    record["common_name"] = common_name
                record["detections"] += 1
                record["confidence_sum"] += confidence
                record["confidence_min"] = min(record["confidence_min"], confidence)
                record["confidence_max"] = max(record["confidence_max"], confidence)
                record["files"].add(path.name)

            file_rows.append(
                {
                    "forest_type": forest,
                    "file": path.name,
                    "detections": kept_rows,
                    "unique_species": len(species_in_file),
                }
            )
            filter_label = "all confidences" if threshold is None else f"confidence > {threshold}"
            print(
                f"  {path.name}: {kept_rows:,} detections ({filter_label}), "
                f"{len(species_in_file)} species",
                file=sys.stderr,
            )

    return [folder.name for folder in forests], stats, file_rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_results(stats: dict[str, dict[str, dict]]):
    forests = list(stats)
    all_species = sorted({sci for forest in forests for sci in stats[forest]})
    common_names = {
        sci: next(
            (stats[forest][sci]["common_name"] for forest in forests if sci in stats[forest]),
            "",
        )
        for sci in all_species
    }

    # 1. Complete species x forest grid (long format).
    species_by_forest = []
    for forest in forests:
        for sci in all_species:
            record = stats[forest].get(sci)
            present = record is not None
            species_by_forest.append(
                {
                    "forest_type": forest,
                    "scientific_name": sci,
                    "common_name": common_names[sci],
                    "present": int(present),
                    "detections": record["detections"] if present else 0,
                    "mean_confidence": round(record["confidence_sum"] / record["detections"], 4)
                    if present
                    else "",
                    "min_confidence": round(record["confidence_min"], 4) if present else "",
                    "max_confidence": round(record["confidence_max"], 4) if present else "",
                    "files_with_detections": len(record["files"]) if present else 0,
                }
            )

    # 2. One row per species: detections and presence per forest, plus status.
    overview = []
    for sci in all_species:
        present_in = [forest for forest in forests if sci in stats[forest]]
        detections = {forest: stats[forest][sci]["detections"] if sci in stats[forest] else 0 for forest in forests}
        if len(present_in) == len(forests):
            status = "all_forests"
        elif len(present_in) == 1:
            status = f"only_{present_in[0]}"
        else:
            status = "shared_" + "_".join(present_in)
        row = {
            "scientific_name": sci,
            "common_name": common_names[sci],
            "forests_present": len(present_in),
            "status": status,
            "total_detections": sum(detections.values()),
        }
        for forest in forests:
            row[f"detections_{forest}"] = detections[forest]
            row[f"present_{forest}"] = int(forest in present_in)
        overview.append(row)

    # 3. Per-forest summary.
    forest_summary = []
    for forest in forests:
        records = stats[forest]
        exclusive = [sci for sci in records if sum(sci in stats[other] for other in forests) == 1]
        shared = [sci for sci in records if sum(sci in stats[other] for other in forests) > 1]
        confidences = [
            record["confidence_sum"] / record["detections"] for record in records.values() if record["detections"]
        ]
        forest_summary.append(
            {
                "forest_type": forest,
                "unique_species": len(records),
                "detections": sum(record["detections"] for record in records.values()),
                "exclusive_species": len(exclusive),
                "shared_with_other_forests": len(shared),
                "mean_confidence": round(sum(confidences) / len(confidences), 4) if confidences else "",
            }
        )

    # 4. Species exclusive to a single forest (tidy, one row per species).
    exclusive_rows = []
    for forest in forests:
        for sci in sorted(stats[forest]):
            if sum(sci in stats[other] for other in forests) == 1:
                exclusive_rows.append(
                    {
                        "forest_type": forest,
                        "scientific_name": sci,
                        "common_name": common_names[sci],
                        "detections": stats[forest][sci]["detections"],
                    }
                )

    # 5. Species present in all forests.
    common_rows = []
    for sci in all_species:
        if all(sci in stats[forest] for forest in forests):
            row = {
                "scientific_name": sci,
                "common_name": common_names[sci],
                "total_detections": sum(stats[forest][sci]["detections"] for forest in forests),
            }
            for forest in forests:
                row[f"detections_{forest}"] = stats[forest][sci]["detections"]
            common_rows.append(row)

    # 6. Pairwise overlap.
    pairwise = []
    pairwise_species = []
    for i, forest_a in enumerate(forests):
        for forest_b in forests[i + 1 :]:
            set_a, set_b = set(stats[forest_a]), set(stats[forest_b])
            shared = set_a & set_b
            union = set_a | set_b
            pairwise.append(
                {
                    "forest_a": forest_a,
                    "forest_b": forest_b,
                    "shared_species": len(shared),
                    "only_in_a": len(set_a - set_b),
                    "only_in_b": len(set_b - set_a),
                    "jaccard_index": round(len(shared) / len(union), 4) if union else "",
                }
            )
            for sci in sorted(shared):
                pairwise_species.append(
                    {
                        "forest_a": forest_a,
                        "forest_b": forest_b,
                        "scientific_name": sci,
                        "common_name": common_names[sci],
                    }
                )

    # 7. Overall species counts across all forest types (count_species-style).
    overall_counts = [
        {
            "scientific_name": sci,
            "common_name": common_names[sci],
            "detections": sum(
                stats[forest][sci]["detections"] for forest in forests if sci in stats[forest]
            ),
            "forests_present": sum(sci in stats[forest] for forest in forests),
        }
        for sci in all_species
    ]
    overall_counts.sort(key=lambda row: (-row["detections"], row["scientific_name"]))

    # 8. Top 10 species per forest.
    top_rows = []
    for forest in forests:
        ranked = sorted(
            stats[forest].items(), key=lambda item: (-item[1]["detections"], item[0])
        )[:10]
        for rank, (sci, record) in enumerate(ranked, start=1):
            top_rows.append(
                {
                    "forest_type": forest,
                    "rank": rank,
                    "scientific_name": sci,
                    "common_name": common_names[sci],
                    "detections": record["detections"],
                }
            )

    return {
        "species_by_forest": species_by_forest,
        "species_overview": overview,
        "forest_summary": forest_summary,
        "exclusive_species": exclusive_rows,
        "common_to_all_forests": common_rows,
        "pairwise_overlap": pairwise,
        "pairwise_shared_species": pairwise_species,
        "overall_species_counts": overall_counts,
        "top_species_by_forest": top_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("datanew"))
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help=(
            "Output folder (default: results_datanew with a threshold, "
            "results_datanew_all_confidence with --all-confidence)."
        ),
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.8,
        help="Keep detections with Confidence greater than this value (default: 0.8).",
    )
    parser.add_argument(
        "--all-confidence",
        action="store_true",
        help="Keep every detection regardless of confidence (overrides --threshold).",
    )
    args = parser.parse_args()

    if not args.data_dir.is_dir():
        raise SystemExit(f"Data folder not found: {args.data_dir}")

    threshold = None if args.all_confidence else args.threshold
    out_dir = args.out_dir
    if out_dir is None:
        out_dir = Path("results_datanew_all_confidence" if args.all_confidence else "results_datanew")

    forests, stats, file_rows = gather(args.data_dir, threshold)
    results = build_results(stats)

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "species_by_forest.csv": (
            [
                "forest_type",
                "scientific_name",
                "common_name",
                "present",
                "detections",
                "mean_confidence",
                "min_confidence",
                "max_confidence",
                "files_with_detections",
            ],
            results["species_by_forest"],
        ),
        "species_overview.csv": (
            [
                "scientific_name",
                "common_name",
                "forests_present",
                "status",
                "total_detections",
                *[f"detections_{forest}" for forest in forests],
                *[f"present_{forest}" for forest in forests],
            ],
            results["species_overview"],
        ),
        "forest_summary.csv": (
            [
                "forest_type",
                "unique_species",
                "detections",
                "exclusive_species",
                "shared_with_other_forests",
                "mean_confidence",
            ],
            results["forest_summary"],
        ),
        "exclusive_species.csv": (
            ["forest_type", "scientific_name", "common_name", "detections"],
            results["exclusive_species"],
        ),
        "common_to_all_forests.csv": (
            ["scientific_name", "common_name", "total_detections", *[f"detections_{forest}" for forest in forests]],
            results["common_to_all_forests"],
        ),
        "pairwise_overlap.csv": (
            ["forest_a", "forest_b", "shared_species", "only_in_a", "only_in_b", "jaccard_index"],
            results["pairwise_overlap"],
        ),
        "pairwise_shared_species.csv": (
            ["forest_a", "forest_b", "scientific_name", "common_name"],
            results["pairwise_shared_species"],
        ),
        "overall_species_counts.csv": (
            ["scientific_name", "common_name", "detections", "forests_present"],
            results["overall_species_counts"],
        ),
        "top_species_by_forest.csv": (
            ["forest_type", "rank", "scientific_name", "common_name", "detections"],
            results["top_species_by_forest"],
        ),
        "file_summary.csv": (
            ["forest_type", "file", "detections", "unique_species"],
            file_rows,
        ),
    }

    for filename, (fieldnames, rows) in outputs.items():
        write_csv(out_dir / filename, fieldnames, rows)

    total_species = len(results["overall_species_counts"])
    total_detections = sum(row["detections"] for row in file_rows)
    filter_label = "none (all detections kept)" if threshold is None else f"Confidence > {threshold}"
    readme = [
        "# datanew bird analysis results",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"Source: `{args.data_dir}`",
        f"Confidence filter: `{filter_label}`",
        f"Forest types: {', '.join(forests)}",
        f"CSV files analysed: {len(file_rows)}",
        f"Detections kept: {total_detections:,}",
        f"Unique species: {total_species}",
        "",
        "## Files",
        "",
        "- `species_by_forest.csv` - tidy long table, one row per species x forest type "
        "(including absent combinations) with detection counts and confidence stats.",
        "- `species_overview.csv` - one row per species with detections, presence and "
        "status (`only_<forest>`, `shared_...`, `all_forests`).",
        "- `forest_summary.csv` - species richness, detections and exclusive/shared counts per forest type.",
        "- `exclusive_species.csv` - species detected in exactly one forest type.",
        "- `common_to_all_forests.csv` - species detected in every forest type.",
        "- `pairwise_overlap.csv` - shared/unique species and Jaccard index for each forest pair.",
        "- `pairwise_shared_species.csv` - tidy list of the species shared by each forest pair.",
        "- `overall_species_counts.csv` - total detections per species across all forest types.",
        "- `top_species_by_forest.csv` - top 10 species by detections in each forest type.",
        "- `file_summary.csv` - detections and unique species per input CSV.",
        "",
        "## Forest summary",
        "",
        "| forest type | species | detections | exclusive species | shared species |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in results["forest_summary"]:
        readme.append(
            f"| {row['forest_type']} | {row['unique_species']} | {row['detections']:,} | "
            f"{row['exclusive_species']} | {row['shared_with_other_forests']} |"
        )
    (out_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

    print(f"\nWrote {len(outputs) + 1} files to {out_dir}", file=sys.stderr)
    print(f"Forest types: {', '.join(forests)}", file=sys.stderr)
    print(f"Detections kept: {total_detections:,}; unique species: {total_species}", file=sys.stderr)
    for row in results["forest_summary"]:
        print(
            f"  {row['forest_type']}: {row['unique_species']} species, "
            f"{row['detections']:,} detections, {row['exclusive_species']} exclusive",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
