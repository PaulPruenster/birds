# Statistics from the PamLaGam2025+ report, applied to this project's data

Source report: `PamLaGam2025plus_Bericht31Aug25.pdf` (Lentner, Niedrist & Riesing,
31 Aug 2025). The report analyses 26 recording devices in February/March 2025
across three forest types: I = primary, II = older secondary, III = young secondary.

This folder reproduces the report's statistics on `analysis_conf0.5/new_data/`
(13 station CSVs, forest types I/II/III) with the same confidence filter
(`Confidence >= 0.8`) and the project's non-bird exclusion list.

## Outputs

| File | Content |
| --- | --- |
| `all_species_counts.csv` | Every species with detections, per forest type and station count |
| `top15_species.csv` | Report-style top-15 table (Tab. 1/2 of the report) |
| `species_richness_by_station.csv` | One row per station: detections and unique species |
| `species_richness_summary.csv` | n, mean, SD, SE, median, min/max and species union per forest type |
| `statistical_tests.csv` | Kruskal-Wallis test and Dunn post-hoc comparisons (Holm-adjusted) |
| `exclusive_shared_species.csv` | Tidy species list with exclusive/shared status |
| `forest_overlap_summary.csv` | Counts of exclusive, pairwise-shared and all-three species |
| `forest_jaccard.csv` | Jaccard similarity/distance between forest types |
| `station_jaccard.csv` | Pairwise Jaccard matrix between stations (long format) |
| `nmds_coordinates.csv` | 2-D NMDS coordinates per station (Jaccard distance) |
| `nmds_summary.csv` | NMDS stress-1 and method metadata |

Rerun with:

```bash
python3 report_statistics_conf0.8/by_device/analyze_report_stats.py
```

Requires `numpy` and `scipy` (plus the standard library). The script imports the
confidence filter and `EXCLUDED_SCIENTIFIC_NAMES` from
`analysis_conf0.5/analyze_conf05.py`, so it stays consistent with the main analysis.

## Figures

`make_figures.py` reads the CSVs above and writes to `figures/`:

| File | Content |
| --- | --- |
| `fig1_species_richness_boxplot.png` | Species per station by forest type, with individual stations |
| `fig2_exclusive_shared_venn.png` | Exclusive and shared species (forest-type level) |
| `fig3_nmds_stations.png` | Station ordination, Jaccard distance, stress-1 |
| `fig4_top15_species.png` | Top 15 species by detections |
| `fig5_forest_jaccard.png` | Jaccard similarity between the three forest types |

Regenerate with:

```bash
python3 report_statistics_conf0.8/by_device/make_figures.py
```

Requires `matplotlib` and `matplotlib-venn` (both undeclared in `pyproject.toml`).

A detailed German explanation of all five figures, including how to read them and what
they mean, is in `Grafiken_Erklaerung.md`.

## Results

### Species richness per station

| Forest type | Stations | Mean ± SD | Median | Species union |
| --- | ---: | ---: | ---: | ---: |
| I (primary) | 5 | 57.2 ± 26.5 | 64 | 125 |
| II (older secondary) | 4 | 89.8 ± 11.6 | 93 | 149 |
| III (young secondary) | 4 | 97.5 ± 33.5 | 103 | 193 |

Kruskal-Wallis: H = 4.843, p = 0.089. No pairwise Dunn comparison is significant
after Holm adjustment. The report found a significant difference between I and III
with 26 stations (means 36 ± 3, 45 ± 3 and 51 ± 4 species for n = 7/9/10); with
only 13 stations and much larger within-group variation here, the same trend is
visible but is not statistically significant.

### Exclusive and shared species (at forest-type level, >= 0.8)

| Category | This data | Report (Fig. 3) |
| --- | ---: | ---: |
| Exclusive to I | 18 | 6 |
| Exclusive to II | 16 | 8 |
| Exclusive to III | 65 | 21 |
| Shared by all three | 84 | 22 |

The report's text and figure caption disagree on the exclusive count for II (5 vs 8);
the figure caption is used in the table above. Differences in sampling period, number
of devices and species-pool filtering explain the different magnitudes.

### Top species

The most frequently detected species here is Chestnut-backed Antbird (*Poliocrania
exsul*, 49,874 detections), followed by Yellow-throated Toucan (*Ramphastos ambiguus*,
29,446) and Pale-breasted Spinetail (*Synallaxis albescens*, 21,650). The report's
top three were Short-billed Pigeon, Gray-chested Dove and Orange-billed Sparrow.
See `top15_species.csv` for the full table.

### Community similarity

Forest-type Jaccard similarities: I–II 0.557, II–III 0.534, I–III 0.413. The 2-D
NMDS of stations has stress-1 = 0.084 (report: 0.10, judged a good representation).

## Limitations / differences from the report

- The report restricted species to the eBird Costa Rica species list. That external
  list is not available in this repository, so no equivalent filter is applied here.
- The report uses February/March 2025; these CSVs cover a different period and only
  13 devices. Absolute numbers are therefore not directly comparable.
- The report's results section mentions ANOVA, while its methods section specifies
  Kruskal-Wallis with Dunn post-hoc; the latter is reproduced here.
- One CSV file = one station. Station IDs are the BirdNET device IDs (e.g. `2MA02704`).
