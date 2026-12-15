# Report-style statistics (Confidence >= 0.8), aggregated by SITE

Same method as `report_statistics_conf0.8/by_device/`, but the analysis unit is the **site/location** (Standort), not the individual recorder device.

Reason: some devices were placed at the same site (~300 m apart). Treating them as independent stations inflates n and can create pseudoreplication. Site mapping comes from `Zurodnung_devices.xlsx`.

## Site mapping (13 devices -> 11 sites)

| Site (analysis unit) | Forest type | Devices |
| --- | --- | --- |
| La Bolsa LB02 (I) | I primary | 2MA02704, 2MA05140 |
| Kammwald RF2-A (I) | I primary | 2MA03751 |
| Finca Alexis OGF3-B (I) | I primary | 2MA04879 |
| Finca Alderli BR01-A (I) | I primary | 2MA05072 |
| San Miguel / Finca Marie BR02-B (II) | II older secondary | 2MA03752 |
| Finca Mondo VB03-B (II) | II older secondary | 2MA04892 |
| Hinter Station Höhe Küche OAF-B (II) | II older secondary | 2MA05116 |
| Valle Mondo VB03-A (II) | II older secondary | 2MA05136 |
| Finca Antonio 22-A (III) | III young secondary | 2MA02811 |
| La Bolsa LB01-A (III) | III young secondary | 2MA05051 |
| Hasienda Eldorado FEL-A/B (III) | III young secondary | 2MA03552, 2MA05139 |

Note: `2MA05051` (LB01-A, La Bolsa, III) is **not** the same site as LB02 La Bolsa (I). `S4A15769` is in the mapping table but not present in `analysis_conf0.5/new_data` and is not included.

## How pooling works

- Detections from devices at the same site are pooled before analysis.
- A species is counted as present at a site if it was detected by any device at that site (Confidence >= 0.8, non-birds excluded).
- Richness/NMDS/tests use sites as units (n = 4/4/3). Forest-level unions use the same pooled site species.

## Results (by site)

| Forest type | Sites (devices) | Mean ± SD | Median | Min-Max | Species union |
| --- | ---: | ---: | ---: | ---: | ---: |
| I (primary) | 4 (5) | 67.2 ± 18.0 | 67.5 | 47-87 | 125 |
| II (older secondary) | 4 (4) | 89.8 ± 11.6 | 93.0 | 73-100 | 149 |
| III (young secondary) | 3 (4) | 100.3 ± 53.3 | 119.0 | 40-142 | 193 |

Kruskal-Wallis: H = 3.341, p = 0.188 (not significant). Dunn post-hoc (Holm): all non-significant.

NMDS (Jaccard, sites): stress-1 = 0.1125.

## Comparison: per device vs per site

| Forest type | Device n | Site n | Device mean ± SD | Site mean ± SD | Device median | Site median | Device min-max | Site min-max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| I | 5 | 4 | 57.2 ± 26.5 | 67.2 ± 18.0 | 64 | 67.5 | 19-90 | 47-87 |
| II | 4 | 4 | 89.8 ± 11.6 | 89.8 ± 11.6 | 93 | 93.0 | 73-100 | 73-100 |
| III | 4 | 3 | 97.5 ± 33.5 | 100.3 ± 53.3 | 103 | 119.0 | 55-129 | 40-142 |

Tests / ordination:

| Metric | Per device | Per site |
| --- | ---: | ---: |
| Kruskal-Wallis H | 4.843 | 3.341 |
| Kruskal-Wallis p | 0.089 | 0.188 |
| NMDS stress-1 | 0.084 | 0.113 |
| n units | 13 devices | 11 sites |

### What changed and why

- **Forest-type composition is identical** (same species unions): Jaccard, overlap counts, exclusive/shared species, beta diversity and top-15 detection totals are unchanged.
- **Type II unchanged** in richness: no paired devices there.
- **Type I changed most**: the two La Bolsa devices (19 and 64 species) become one site with 87 species (pooling adds species seen by either device). This removes the extreme low outlier (19) and raises the mean (57.2 -> 67.2).
- **Type III changed**: the Eldorado pair (119, 129) becomes one site with 142 species; n drops to 3 and variance becomes very large because the remaining sites are 40, 119/pooled 142.
- **Significance remains absent** (p gets larger, 0.089 -> 0.188), mainly because n is smaller.
- **NMDS stress increases** slightly (0.084 -> 0.113) with fewer points but remains acceptable.

## Files

- `analyze_report_stats_by_site.py` - reproducible analysis
- `site_device_mapping.csv` - explicit device-to-site mapping
- `species_richness_by_site.csv`, `species_richness_summary.csv`, `statistical_tests.csv`
- `all_species_counts.csv`, `top15_species.csv`, `exclusive_shared_species.csv`, `forest_overlap_summary.csv`
- `forest_jaccard.csv`, `site_jaccard.csv`, `nmds_coordinates.csv`, `nmds_summary.csv`
- `beta_diversity_pairwise.csv`, `beta_diversity_multiple.csv`
- `comparison_device_vs_site.csv`, `comparison_tests_device_vs_site.csv`
- `figures/` - same figure set as per-device analysis
- `make_figures.py` - figure generation

Regenerate:

```bash
python3 report_statistics_conf0.8/by_site/analyze_report_stats_by_site.py
```
