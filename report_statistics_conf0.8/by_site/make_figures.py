#!/usr/bin/env python3
"""Generate figures for the by-site (pooled devices) report statistics."""
from __future__ import annotations
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib_venn import venn3

BASE_DIR = Path(__file__).resolve().parent
FIG_DIR = BASE_DIR / 'figures'
FOREST_KEYS = ["forest_type_i", "forest_type_ii", "forest_type_iii"]
FOREST_LABELS = ["I\nprimary", "II\nolder secondary", "III\nyoung secondary"]
COLORS = {"forest_type_i": "#2ca02c", "forest_type_ii": "#d62728", "forest_type_iii": "#9467bd"}

def read_csv(name):
    with (BASE_DIR / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))

def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG_DIR / name, dpi=150, bbox_inches='tight'); plt.close(fig); print(f"  {name}")

def richness_boxplot():
    rows = read_csv('species_richness_by_site.csv')
    groups = [[int(r['species']) for r in rows if r['forest_type'] == k] for k in FOREST_KEYS]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    box = ax.boxplot(groups, tick_labels=FOREST_LABELS, patch_artist=True, showmeans=True, widths=0.55)
    for patch, k in zip(box['boxes'], FOREST_KEYS):
        patch.set_facecolor(COLORS[k]); patch.set_alpha(0.35)
    for idx, (k, values) in enumerate(zip(FOREST_KEYS, groups), start=1):
        ax.scatter([idx + 0.06 * ((i % 3) - 1) for i in range(len(values))], values, color=COLORS[k], edgecolor='white', s=45, zorder=3)
        ax.text(idx, max(values) + 1.5, f"n={len(values)}", ha='center', fontsize=9)
    ax.set_ylabel('Species per site (Confidence >= 0.8, devices pooled)')
    ax.set_title('Species richness per forest type (one point = one site)')
    ax.grid(axis='y', alpha=0.25); save(fig, 'fig1_species_richness_boxplot.png')

def venn_diagram():
    rows = read_csv('exclusive_shared_species.csv')
    sets = {k: set() for k in FOREST_KEYS}
    for row in rows:
        status, sci = row['status'], row['scientific_name']
        if status == 'shared_all_three':
            for g in sets.values(): g.add(sci)
        elif status.startswith('exclusive_forest_type_'):
            sets['forest_type_' + status.rsplit('_', 1)[1]].add(sci)
        elif status.startswith('shared_forest_type_'):
            for k in status.removeprefix('shared_').split('_and_'): sets[k].add(sci)
    fig, ax = plt.subplots(figsize=(9, 7))
    v = venn3([sets[k] for k in FOREST_KEYS], set_labels=['I primary', 'II older secondary', 'III young secondary'], set_colors=[COLORS[k] for k in FOREST_KEYS], alpha=0.45)
    for t in v.set_labels:
        if t: t.set_fontsize(11)
    for t in v.subset_labels:
        if t: t.set_fontsize(9)
    ax.set_title('Exclusive and shared bird species (Confidence >= 0.8, by site)'); save(fig, 'fig2_exclusive_shared_venn.png')

def nmds_plot():
    rows = read_csv('nmds_coordinates.csv')
    stress = next(r['value'] for r in read_csv('nmds_summary.csv') if r['metric'] == 'stress_1')
    fig, ax = plt.subplots(figsize=(9, 6.5))
    for k in FOREST_KEYS:
        group = [r for r in rows if r['forest_type'] == k]
        x = [float(r['nmds1']) for r in group]; y = [float(r['nmds2']) for r in group]
        ax.scatter(x, y, color=COLORS[k], s=70, edgecolor='white', label=FOREST_LABELS[FOREST_KEYS.index(k)].replace('\n', ' '))
        for r, xi, yi in zip(group, x, y):
            ax.annotate(r['site_id'].replace('site_', ''), (xi, yi), xytext=(4, 4), textcoords='offset points', fontsize=6)
    ax.axhline(0, color='grey', linewidth=0.7, alpha=0.5); ax.axvline(0, color='grey', linewidth=0.7, alpha=0.5)
    ax.set_xlabel('NMDS 1'); ax.set_ylabel('NMDS 2'); ax.set_title(f'NMDS of sites (Jaccard distance, stress-1 = {stress})')
    ax.legend(title='Forest type'); ax.grid(alpha=0.2); save(fig, 'fig3_nmds_sites.png')

def top_species_chart():
    rows = read_csv('top15_species.csv')
    labels = [f"{r['common_name']} ({r['scientific_name']})" for r in rows][::-1]
    values = [int(r['detections']) for r in rows][::-1]
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(labels, values, color='#4c72b0'); ax.set_xlabel('Detections (Confidence >= 0.8)'); ax.set_title('Top 15 species by number of detections')
    for value, y in zip(values, range(len(values))): ax.text(value + max(values) * 0.01, y, f"{value:,}", va='center', fontsize=8)
    ax.set_xlim(0, max(values) * 1.13); ax.grid(axis='x', alpha=0.25); save(fig, 'fig4_top15_species.png')

def jaccard_heatmap():
    rows = read_csv('forest_jaccard.csv'); matrix = [[1.0] * 3 for _ in range(3)]
    for r in rows:
        i = FOREST_KEYS.index(r['forest_a']); j = FOREST_KEYS.index(r['forest_b']); v = float(r['jaccard_similarity']); matrix[i][j] = matrix[j][i] = v
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(matrix, cmap='Blues', vmin=0, vmax=1)
    ax.set_xticks(range(3), [l.replace('\n', ' ') for l in FOREST_LABELS]); ax.set_yticks(range(3), [l.replace('\n', ' ') for l in FOREST_LABELS])
    for i in range(3):
        for j in range(3): ax.text(j, i, f"{matrix[i][j]:.2f}", ha='center', va='center', color='white' if matrix[i][j] > 0.6 else 'black', fontsize=11)
    fig.colorbar(im, ax=ax, label='Jaccard similarity'); ax.set_title('Similarity of forest-type bird communities (by site)'); save(fig, 'fig5_forest_jaccard.png')

def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Writing figures to {FIG_DIR}")
    richness_boxplot(); venn_diagram(); nmds_plot(); top_species_chart(); jaccard_heatmap()

if __name__ == '__main__':
    main()
