# datanew bird analysis results

Generated: 2026-11-03T10:37:19
Source: `datanew`
Confidence filter: `Confidence > 0.8`
Forest types: foresttype_1, foresttype_2, foresttype_3
CSV files analysed: 15
Detections kept: 13,058
Unique species: 145

## Files

- `species_by_forest.csv` - tidy long table, one row per species x forest type (including absent combinations) with detection counts and confidence stats.
- `species_overview.csv` - one row per species with detections, presence and status (`only_<forest>`, `shared_...`, `all_forests`).
- `forest_summary.csv` - species richness, detections and exclusive/shared counts per forest type.
- `exclusive_species.csv` - species detected in exactly one forest type.
- `common_to_all_forests.csv` - species detected in every forest type.
- `pairwise_overlap.csv` - shared/unique species and Jaccard index for each forest pair.
- `pairwise_shared_species.csv` - tidy list of the species shared by each forest pair.
- `overall_species_counts.csv` - total detections per species across all forest types.
- `top_species_by_forest.csv` - top 10 species by detections in each forest type.
- `file_summary.csv` - detections and unique species per input CSV.

## Forest summary

| forest type | species | detections | exclusive species | shared species |
| --- | ---: | ---: | ---: | ---: |
| foresttype_1 | 63 | 3,061 | 5 | 58 |
| foresttype_2 | 92 | 3,853 | 22 | 70 |
| foresttype_3 | 111 | 6,144 | 39 | 72 |
