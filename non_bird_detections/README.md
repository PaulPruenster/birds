# Non-bird detections

Tables documenting non-avian species found in the BirdNET data. These are false
positives and are not part of any bird-community analysis.

## Humpback whale (*Megaptera novaeangliae*)

- `humpback_whale_locations.csv` — one row per detection (70 rows), with forest type,
  source CSV, CSV line number, confidence, date/time, audio file and clip window.
- `humpback_whale_summary.csv` — the same detections aggregated per source file.

Source: `analysis_conf0.5/new_data/Forest_Type_{I,II,III}/` (the files are already
filtered to `Confidence >= 0.5`). No humpback-whale detections occur in `datanew/`
or the Excel data. Maximum confidence is 0.790, so none ever appeared in the
`>= 0.8` results. They were present in the `>= 0.5` results until Dec 2026, when
`EXCLUDED_SCIENTIFIC_NAMES` in `analyze_conf05.py` was introduced; all current
`analysis_conf0.5` results are bird-only.

Line numbers are 1-based and include the CSV header. Confidence values are copied
unchanged from the source files.
