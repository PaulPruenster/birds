# AGENTS.md — birds

Guidance for agents working in this repository. Read this before changing code or data.

## What this project is

Analysis of BirdNET acoustic bird detections from three forest types (La Gamba / Chirpity
field data). The recurring question is: **which bird species are unique to, exclusive to,
or shared between the three forest types**, and how do results change with the detection
confidence threshold? There is no application, no tests and no package structure — this is
a collection of analysis scripts plus their committed CSV/figure outputs.

Forest types are consistently **three**, but the naming changes by dataset generation:

| Dataset generation | Forest labels | Species key used |
| --- | --- | --- |
| legacy Excel (`unique_forest_type/`) | `one`, `two`, `three` | often `common_name` |
| `analysis_conf0.5/` CSVs | `forest_type_i`, `forest_type_ii`, `forest_type_iii` | `scientific_name` |
| `datanew/` CSVs (current) | `foresttype_1`, `foresttype_2`, `foresttype_3` | `scientific_name` |

**Prefer scientific names.** Common names were used in the legacy scripts and are known to
be ambiguous; newer analyses deliberately key on `scientific_name` and only carry
`common_name` along for display.

## Environment

- Python 3.12 (`.python-version`); dependencies in `pyproject.toml` (`pandas`, `openpyxl`),
  lockfile `uv.lock`. Use `uv run ...` where possible.
- `datanew_analysis.py` and `analyze_conf05.py` are **standard library only**.
- `make_figures.py` needs **Pillow**, which is *not* declared in `pyproject.toml`, and
  hard-codes Linux DejaVu font paths under `/usr/share/fonts/...` (will fail on Windows
  without adjustment).
- `report_statistics_conf0.8/by_device/analyze_report_stats.py` needs **numpy** and **scipy**, also not
  declared in `pyproject.toml`. They were installed with `pip install --user` here;
  add them to the project dependencies if this workflow becomes official.
- `report_statistics_conf0.8/by_device/make_figures.py` needs **matplotlib** and **matplotlib-venn**
  (also undeclared); it writes `report_statistics_conf0.8/by_device/figures/*.png`.
- `main.py` is an untouched template (`print("Hello from birds!")`) — ignore it.
- Root `README.md` is empty. Do not assume it documents anything.

## Repository map

```
datanew_analysis.py                 CURRENT pipeline: datanew/ -> results_datanew*/
datanew/foresttype_{1,2,3}/         Raw BirdNET combined CSVs (15 files, ~599 MB uncompressed)
                                    .csv is gitignored; .csv.gz is tracked (~28 MB) and authoritative
results_datanew/                    Committed outputs, Confidence > 0.8 (default)
results_datanew_all_confidence/     Committed outputs, no confidence filter
analysis_conf0.5/
  analyze_conf05.py                 stdlib analysis of new_data/ CSVs (threshold >= 0.5 default)
  new_data/Forest_Type_{I,II,III}/  CSVs already filtered to Confidence >= 0.5
  results_conf0.5/, results_conf0.8/, species_counts_conf0.{5,8}/, figures/
  make_figures.py                   Pillow-only figure generation (6 PNGs)
count_species/                      Legacy pandas exploration of data.xlsx / data_new.csv
non_bird_detections/                Tables of non-avian false positives (humpback whale etc.)
report_statistics_conf0.8/           Report-style statistics (Confidence >= 0.8)
  by_device/                        per recorder device (13 units)
  by_site/                          devices pooled by site (11 units; 2 same-site pairs)
unique_forest_type/                 Legacy Excel-based analysis + validation scripts
  data/{one,two,three}/*.xlsx       BirdNET Excel exports (sheets: Beobachtungen,
                                    HaeufigeArten_conf>0.8)
  results_common_name/, results_scientific_name/, *.csv, results.zip
```

## Canonical workflow (`datanew`)

Run from the repository root:

```bash
uv run python datanew_analysis.py                       # Confidence > 0.8 -> results_datanew/
uv run python datanew_analysis.py --threshold 0.7       # same format, different threshold
uv run python datanew_analysis.py --all-confidence      # -> results_datanew_all_confidence/
uv run python datanew_analysis.py --data-dir X --out-dir Y --threshold T
```

The script auto-discovers all subfolders of `--data-dir` as forest types, reads both
`*.csv` and `*.csv.gz` (prefers `.gz` when both exist), and writes 10 CSVs plus an
auto-generated `README.md` to `--out-dir`. Output tables: `species_by_forest.csv`
(long species × forest grid), `species_overview.csv`, `forest_summary.csv`,
`exclusive_species.csv`, `common_to_all_forests.csv`, `pairwise_overlap.csv`,
`pairwise_shared_species.csv`, `overall_species_counts.csv`, `top_species_by_forest.csv`,
`file_summary.csv`.

**Sanity-check baselines** (helpful when verifying changes):

| Run | Detections | Species | Forest 1 / 2 / 3 species |
| --- | ---: | ---: | --- |
| `datanew`, `> 0.8` | 13,058 | 145 | 63 / 92 / 111 |
| `datanew`, all confidence | 3,133,848 | 518 | 330 / 392 / 518 |
| `analysis_conf0.5/new_data`, `>= 0.5` | 422,870 | 415 | 250 / 288 / 356 |
| same data, `>= 0.8` | 192,886 | 241 | 125 / 149 / 193 |

Non-bird false positives are excluded from every `analysis_conf0.5` output via
`EXCLUDED_SCIENTIFIC_NAMES` in `analyze_conf05.py`: *Canis latrans*, *Alouatta
palliata*, *Cebus capucinus*, *Megaptera novaeangliae*, *Potos flavus*. Only the
coyote rows were deleted from raw `new_data/`; the other non-bird detections remain
in the raw CSVs and are documented in `non_bird_detections/`.

## Conventions and gotchas

1. **Threshold semantics differ between pipelines.** `datanew_analysis.py` keeps
   detections with `confidence > threshold` (strictly greater); `analyze_conf05.py` keeps
   `>= min_confidence`. Do not silently change one to match the other — it changes counts
   and will invalidate committed results/figures. Default threshold everywhere is 0.8;
   `analysis_conf0.5` inputs are already pre-filtered at 0.5.
2. **Do not mix filtered and unfiltered results.** `--all-confidence` results are dominated
   by low-confidence noise (mean confidence ~0.02–0.12) and are not comparable to the
   `> 0.8` tables. Keep the two output directories separate.
3. **Results are tracked in git.** Regenerating outputs modifies tracked CSVs and the
   generated `README.md` (which embeds a timestamp). Only regenerate when asked, and
   review the diff. Never add raw `datanew/**/*.csv` files — they are deliberately ignored.
4. **Fresh clones have no uncompressed `datanew` CSVs.** The `.csv.gz` files are the source
   of truth; `datanew_analysis.py` handles both transparently.
5. **`analysis_conf0.5` output-directory mismatch (partially fixed).** The committed
   folders are `results_conf0.5/` and `results_conf0.8/`. `make_figures.py` now reads
   `results_conf0.5/`, but `analyze_conf05.py` still defaults to `results/`; pass
   `--results-dir results_conf0.5 --counts-dir species_counts_conf0.5` (and the `0.8`
   equivalents) to reproduce the committed state.
6. **Legacy `unique_forest_type/` scripts use relative paths** (`data/`,
   `results_common_name/`, `results_scientific_name/`) and only work when run with that
   directory as the working directory. They also use a mix of common and scientific names,
   read specific Excel sheet names, and contain exploratory/debug scripts (`search.py`,
   `missing.py`, `test_all.py`, `test_exclusive.py`). Treat them as historical reference,
   not as the pipeline to extend.
7. `count_species/bird_analysis` is a zero-byte file; ignore it. Two stale LibreOffice
   lock files in `unique_forest_type/data/one/` should also be ignored.
8. Recurring data quirks in `datanew/foresttype_*`: duplicate/retry recordings
   (`*_2Versuch`, `2er_Versuch`), a misnamed file (`2MA05140_konnte_nicht_verschoben_werden`),
   and filenames containing spaces. All are counted as separate files by design (15 total).
   Sorting uses a natural sort so `foresttype_2` precedes `foresttype_10`.

## Where to make changes

- New analysis over the current data → add a script at the root that reuses the reading
  helpers in `datanew_analysis.py` (`_open_text`, `read_file`, `gather`) instead of
  reimplementing CSV parsing. Write outputs to a new `results_*` directory rather than
  overwriting existing ones.
- New table in the main pipeline → update **both** `build_results()` and the `outputs`
  dict in `main()` of `datanew_analysis.py`, plus the generated README file list.
- Figures → `analysis_conf0.5/make_figures.py` (Pillow); add Pillow to `pyproject.toml`
  if that workflow becomes official.
- Never hard-code absolute paths; use `Path(__file__).resolve().parent` as in
  `analyze_conf05.py`, or explicit CLI args as in `datanew_analysis.py`.

## Verification checklist

- Run the script on a small `--data-dir` or with a new `--out-dir` before touching
  committed results.
- Check detected forest types, file count, kept detections and species count against the
  baselines above (accounting for any intentional threshold change).
- Confirm species identity is by `scientific_name`, and that `common_name` is only a label.
- Confirm no raw `datanew/*.csv` or generated `__pycache__` files are staged.
- If results change intentionally, explain the cause (threshold, input files, bug fix) in
  the final response.
