# Report-style statistics (Confidence >= 0.8)

This folder groups the report-style analyses (based on `analysis_conf0.5/new_data/`, Confidence >= 0.8, non-birds excluded).

## Structure

- `by_device/` — analysis per recorder device (13 units: 5/4/4). Contains richness tests, Jaccard/NMDS, beta diversity, figures, and explanation.
- `by_site/` — same analysis but devices at the same physical site are pooled (11 units: 4/4/3). Includes the device-vs-site comparison and additional ecological analyses.

## Which one to use?

- Use **`by_site/`** as the methodologically safer default (avoids pseudoreplication from same-site device pairs).
- Use **`by_device/`** when you need device-level detail or direct comparison with the original per-device layout.

See `by_device/README.md` and `by_site/README.md` for details.
