#!/usr/bin/env python3
"""Generate summary figures for the analysis_conf0.5 results.

Reads the CSV outputs produced by analyze_conf05.py and writes PNG figures to
analysis_conf0.5/figures/. Uses Pillow only (no matplotlib required).
"""

import csv
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
RESULTS_05 = BASE_DIR / "results_conf0.5"
RESULTS_08 = BASE_DIR / "results_conf0.8"
COUNTS_05 = BASE_DIR / "species_counts_conf0.5"
COUNTS_08 = BASE_DIR / "species_counts_conf0.8"
FIG_DIR = BASE_DIR / "figures"

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

C05 = (76, 114, 176)       # blue   - confidence >= 0.5
C08 = (221, 132, 82)       # orange - confidence >= 0.8
GREY = (90, 90, 90)
LIGHT = (225, 225, 225)
WHITE = (255, 255, 255)


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD_PATH if bold else FONT_PATH, size)


def load_species_set(path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {row["scientific_name"] for row in csv.DictReader(handle)}


def load_counts(path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            (row["scientific_name"], row["common_name"], int(row["count"]))
            for row in csv.DictReader(handle)
        ]


def load_summary(path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {
            (row["category"], row["metric"]): int(row["count"])
            for row in csv.DictReader(handle)
        }


def nice_ceil(value):
    """Round up to a pleasant axis maximum."""
    if value <= 0:
        return 1
    exp = 10 ** math.floor(math.log10(value))
    for factor in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        candidate = factor * exp
        if candidate >= value:
            return candidate
    return 10 * exp


def draw_text(draw, xy, text, size, bold=False, anchor="la", fill=(30, 30, 30)):
    draw.text(xy, text, font=font(size, bold), anchor=anchor, fill=fill)


def fmt_int(v):
    return f"{int(round(v)):,}"


def grouped_bars(img, box, categories, series, title, y_label, y_max=None,
                 value_fmt=fmt_int):
    """Vertical grouped bar chart.

    box: (left, top, right, bottom) in pixels.
    series: list of (name, values, color).
    """
    draw = ImageDraw.Draw(img)
    left, top, right, bottom = box
    values = [v for _, vals, _ in series for v in vals]
    max_v = nice_ceil(max(values) if y_max is None else y_max)

    # Axes
    draw.line([(left, top), (left, bottom), (right, bottom)], fill=GREY, width=2)

    # Y ticks
    n_ticks = 5
    for i in range(n_ticks + 1):
        v = max_v * i / n_ticks
        y = bottom - (bottom - top) * i / n_ticks
        draw.line([(left - 6, y), (left, y)], fill=GREY, width=2)
        draw.line([(left, y), (right, y)], fill=LIGHT, width=1)
        draw_text(draw, (left - 10, y), value_fmt(v), 14, anchor="rm", fill=GREY)

    draw_text(draw, (left - 10, top - 34), y_label, 15, bold=True, anchor="lm")

    # Bars
    n_cat = len(categories)
    n_series = len(series)
    group_w = (right - left) / n_cat
    bar_w = group_w * 0.72 / n_series
    gap = group_w * 0.14
    for ci, cat in enumerate(categories):
        group_left = left + ci * group_w + gap
        for si, (name, vals, color) in enumerate(series):
            v = vals[ci]
            bar_h = (bottom - top) * (v / max_v)
            x0 = group_left + si * bar_w
            x1 = x0 + bar_w - 2
            y0 = bottom - bar_h
            draw.rectangle([x0, y0, x1, bottom], fill=color)
            draw_text(draw, ((x0 + x1) / 2, y0 - 4), value_fmt(v), 13,
                      anchor="ls", fill=(30, 30, 30))
        draw_text(draw, (left + ci * group_w + group_w / 2, bottom + 8), cat,
                  15, bold=True, anchor="ma")

    draw_text(draw, ((left + right) / 2, top - 62), title, 19, bold=True,
              anchor="mm")

    # Legend
    legend_x = right - 12
    for name, _, color in reversed(series):
        draw.rectangle([legend_x - 14, top - 26, legend_x - 2, top - 14],
                       fill=color)
        draw_text(draw, (legend_x - 20, top - 26), name, 14, anchor="rm")
        legend_x -= 20 + 14 + 12 + 9 * len(name)


def grouped_hbars(img, box, labels, series, title, x_label,
                  value_fmt=fmt_int, secondary_labels=None):
    """Horizontal grouped bar chart (labels on the left)."""
    draw = ImageDraw.Draw(img)
    left, top, right, bottom = box
    values = [v for _, vals, _ in series for v in vals]
    max_v = nice_ceil(max(values))

    draw.line([(left, top), (left, bottom)], fill=GREY, width=2)
    draw.line([(left, bottom), (right, bottom)], fill=GREY, width=2)

    n_ticks = 5
    for i in range(n_ticks + 1):
        v = max_v * i / n_ticks
        x = left + (right - left) * i / n_ticks
        draw.line([(x, bottom), (x, bottom + 6)], fill=GREY, width=2)
        draw.line([(x, top), (x, bottom)], fill=LIGHT, width=1)
        draw_text(draw, (x, bottom + 10), value_fmt(v), 13, anchor="ma",
                  fill=GREY)
    draw_text(draw, ((left + right) / 2, bottom + 34), x_label, 15, bold=True,
              anchor="ma")

    n_rows = len(labels)
    n_series = len(series)
    row_h = (bottom - top) / n_rows
    bar_h = row_h * 0.72 / n_series
    for ri, label in enumerate(labels):
        y_base = top + ri * row_h + row_h * 0.14
        if secondary_labels:
            draw_text(draw, (left - 12, y_base + row_h * 0.30), label, 14,
                      anchor="rm")
            draw_text(draw, (left - 12, y_base + row_h * 0.74),
                      secondary_labels[ri], 11, anchor="rm", fill=GREY)
        else:
            draw_text(draw, (left - 12, y_base + row_h * 0.36), label, 14,
                      anchor="rm")
        for si, (name, vals, color) in enumerate(series):
            v = vals[ri]
            x_end = left + (right - left) * (v / max_v)
            y0 = y_base + si * bar_h
            draw.rectangle([left, y0, x_end, y0 + bar_h - 2], fill=color)
            draw_text(draw, (x_end + 6, y0 + bar_h / 2 - 1), value_fmt(v), 12,
                      anchor="lm", fill=(30, 30, 30))

    draw_text(draw, ((left + right) / 2, top - 40), title, 19, bold=True,
              anchor="mm")

    legend_x = right - 12
    for name, _, color in reversed(series):
        draw.rectangle([legend_x - 14, top - 24, legend_x - 2, top - 12],
                       fill=color)
        draw_text(draw, (legend_x - 20, top - 24), name, 14, anchor="rm")
        legend_x -= 20 + 14 + 12 + 9 * len(name)


def line_plot(img, box, series, title, x_label, y_label, y_ticks,
              y_tick_labels, x_ticks=None):
    """Simple line plot; y values are fractions of the plot height."""
    draw = ImageDraw.Draw(img)
    left, top, right, bottom = box
    draw.line([(left, top), (left, bottom), (right, bottom)], fill=GREY, width=2)

    y_max_tick = max(y_ticks)
    for v, label in zip(y_ticks, y_tick_labels):
        y = bottom - (bottom - top) * (v / y_max_tick)
        draw.line([(left - 6, y), (left, y)], fill=GREY, width=2)
        draw.line([(left, y), (right, y)], fill=LIGHT, width=1)
        draw_text(draw, (left - 10, y), label, 13, anchor="rm", fill=GREY)

    max_x = max(len(vals) for _, vals, _ in series)
    if x_ticks:
        for v, label in x_ticks:
            x = left + (right - left) * (v / (max_x - 1))
            draw.line([(x, bottom), (x, bottom + 6)], fill=GREY, width=2)
            draw_text(draw, (x, bottom + 10), label, 13, anchor="ma",
                      fill=GREY)
    for name, vals, color in series:
        points = [
            (
                left + (right - left) * (i / (max_x - 1)),
                bottom - (bottom - top) * vals[i],
            )
            for i in range(len(vals))
        ]
        draw.line(points, fill=color, width=3)

    draw_text(draw, ((left + right) / 2, top - 62), title, 19, bold=True,
              anchor="mm")
    draw_text(draw, ((left + right) / 2, bottom + 34), x_label, 15, bold=True,
              anchor="ma")
    draw_text(draw, (left - 10, top - 34), y_label, 15, bold=True, anchor="lm")

    legend_x = right - 12
    for name, _, color in reversed(series):
        draw.line([legend_x - 14, top - 18, legend_x - 2, top - 18], fill=color,
                  width=4)
        draw_text(draw, (legend_x - 20, top - 24), name, 14, anchor="rm")
        legend_x -= 20 + 14 + 12 + 9 * len(name)


def venn(img, box, counts, title):
    """Three-set Venn diagram with exact region counts.

    counts: dict with keys only_i, only_ii, only_iii, i_ii, i_iii, ii_iii, all.
    """
    left, top, right, bottom = box
    width = right - left
    height = bottom - top
    cx = left + width / 2
    r = width * 0.21

    c1 = (cx, top + height * 0.36)
    c2 = (cx - width * 0.19, top + height * 0.60)
    c3 = (cx + width * 0.19, top + height * 0.60)

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for c, color in ((c1, (76, 114, 176)), (c2, (85, 168, 104)),
                     (c3, (196, 78, 82))):
        od.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r],
                   fill=color + (65,))
        od.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r],
                   outline=(255, 255, 255, 230), width=7)
        od.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r],
                   outline=color + (255,), width=2)
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"),
              (0, 0))
    draw = ImageDraw.Draw(img)

    center = ((c1[0] + c2[0] + c3[0]) / 3, (c1[1] + c2[1] + c3[1]) / 3)
    positions = {
        "only_i": (c1[0], c1[1] - r * 0.42),
        "only_ii": (c2[0] - r * 0.62, c2[1] + r * 0.05),
        "only_iii": (c3[0] + r * 0.62, c3[1] + r * 0.05),
        "i_ii": ((c1[0] + c2[0]) / 2 - 26, (c1[1] + c2[1]) / 2 - 30),
        "i_iii": ((c1[0] + c3[0]) / 2 + 26, (c1[1] + c3[1]) / 2 - 30),
        "ii_iii": ((c2[0] + c3[0]) / 2, (c2[1] + c3[1]) / 2 + 34),
        "all": center,
    }
    for key, (x, y) in positions.items():
        label = str(counts[key])
        f = font(20, bold=True)
        bbox = draw.textbbox((0, 0), label, font=f)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.rectangle([x - w / 2 - 7, y - h / 2 - 6, x + w / 2 + 7,
                        y + h / 2 + 6], fill=WHITE)
        draw_text(draw, (x, y), label, 20, bold=True, anchor="mm")

    draw_text(draw, (c1[0], c1[1] - r - 26), "Forest I", 16, bold=True,
              anchor="mm", fill=(50, 80, 130))
    draw_text(draw, (c2[0] - r * 0.95, c2[1] + r + 22), "Forest II", 16,
              bold=True, anchor="mm", fill=(50, 120, 70))
    draw_text(draw, (c3[0] + r * 0.95, c3[1] + r + 22), "Forest III", 16,
              bold=True, anchor="mm", fill=(140, 55, 60))

    draw_text(draw, ((left + right) / 2, top - 30), title, 19, bold=True,
              anchor="mm")


def venn_counts(set_i, set_ii, set_iii):
    all_three = set_i & set_ii & set_iii
    return {
        "only_i": len(set_i - set_ii - set_iii),
        "only_ii": len(set_ii - set_i - set_iii),
        "only_iii": len(set_iii - set_i - set_ii),
        "i_ii": len((set_i & set_ii) - set_iii),
        "i_iii": len((set_i & set_iii) - set_ii),
        "ii_iii": len((set_ii & set_iii) - set_i),
        "all": len(all_three),
    }


def fmt_thousands(v):
    return f"{int(round(v)):,}" if v >= 1000 else str(int(round(v)))


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    s05 = load_summary(RESULTS_05 / "summary_all.csv")
    s08 = load_summary(RESULTS_08 / "summary_all.csv")

    keys = ["forest_type_i", "forest_type_ii", "forest_type_iii"]
    labels = ["Forest I", "Forest II", "Forest III"]

    # ---- Fig 1: unique + exclusive per forest ----------------------------
    img = Image.new("RGB", (1200, 560), WHITE)
    draw_text(ImageDraw.Draw(img), (600, 24),
              "Species per forest type", 24, bold=True, anchor="ma")
    grouped_bars(
        img, (90, 120, 560, 440), labels,
        [(">= 0.5", [s05[("unique_species", k)] for k in keys], C05),
         (">= 0.8", [s08[("unique_species", k)] for k in keys], C08)],
        "Unique species", "species",
    )
    grouped_bars(
        img, (700, 120, 1150, 440), labels,
        [(">= 0.5", [s05[("exclusive_species", k)] for k in keys], C05),
         (">= 0.8", [s08[("exclusive_species", k)] for k in keys], C08)],
        "Exclusive species (only in that forest)", "species",
    )
    img.save(FIG_DIR / "fig1_unique_exclusive.png")

    # ---- Fig 2: shared species ------------------------------------------
    cats = ["All three", "I & II", "I & III", "II & III", "In >= 2"]
    metrics = ["common_to_all_forests", "common_in_forest_type_i_and_forest_type_ii",
               "common_in_forest_type_i_and_forest_type_iii",
               "common_in_forest_type_ii_and_forest_type_iii",
               "species_in_at_least_two_forests"]
    img = Image.new("RGB", (1100, 560), WHITE)
    draw_text(ImageDraw.Draw(img), (550, 24), "Shared species between forests",
              24, bold=True, anchor="ma")
    grouped_bars(
        img, (90, 120, 1010, 440), cats,
        [(">= 0.5", [s05[("common_species", m)] for m in metrics], C05),
         (">= 0.8", [s08[("common_species", m)] for m in metrics], C08)],
        "", "species",
    )
    img.save(FIG_DIR / "fig2_shared_species.png")

    # ---- Fig 3: detections per forest ------------------------------------
    img = Image.new("RGB", (900, 540), WHITE)
    draw_text(ImageDraw.Draw(img), (450, 24), "Detections per forest type",
              24, bold=True, anchor="ma")
    grouped_bars(
        img, (100, 120, 820, 440), labels,
        [(">= 0.5", [s05[("detections", k)] for k in keys], C05),
         (">= 0.8", [s08[("detections", k)] for k in keys], C08)],
        "", "detections", value_fmt=fmt_thousands,
    )
    img.save(FIG_DIR / "fig3_detections.png")

    # ---- Fig 4: top species ----------------------------------------------
    counts05 = load_counts(COUNTS_05 / "species_counts_all_forests.csv")
    counts08 = dict((sci, n) for sci, _, n in load_counts(
        COUNTS_08 / "species_counts_all_forests.csv"))
    top = counts05[:15]
    species_labels = [sci for sci, _, _ in top]
    common_labels = [com for _, com, _ in top]
    vals05 = [n for _, _, n in top]
    vals08 = [counts08.get(sci, 0) for sci in species_labels]

    img = Image.new("RGB", (1200, 700), WHITE)
    draw_text(ImageDraw.Draw(img), (600, 24),
              "Top 15 species by detections (conf >= 0.5)",
              22, bold=True, anchor="ma")
    grouped_hbars(
        img, (380, 90, 1080, 640), species_labels,
        [(">= 0.5", vals05, C05), (">= 0.8", vals08, C08)],
        "", "detections", value_fmt=fmt_thousands,
        secondary_labels=common_labels,
    )
    img.save(FIG_DIR / "fig4_top_species.png")

    # ---- Fig 5: Venn diagrams --------------------------------------------
    set05 = {k: load_species_set(RESULTS_05 / f"{k}_unique_birds.csv")
             for k in keys}
    set08 = {k: load_species_set(RESULTS_08 / f"{k}_unique_birds.csv")
             for k in keys}
    img = Image.new("RGB", (1200, 680), WHITE)
    draw_text(ImageDraw.Draw(img), (600, 24),
              "Forest type overlap (unique species)", 24, bold=True,
              anchor="ma")
    venn(img, (60, 120, 580, 610), venn_counts(set05["forest_type_i"],
                                              set05["forest_type_ii"],
                                              set05["forest_type_iii"]),
          "Confidence >= 0.5")
    venn(img, (640, 120, 1160, 610), venn_counts(set08["forest_type_i"],
                                               set08["forest_type_ii"],
                                               set08["forest_type_iii"]),
          "Confidence >= 0.8")
    img.save(FIG_DIR / "fig5_venn.png")

    # ---- Fig 6: rank-abundance -------------------------------------------
    counts05_sorted = sorted((n for _, _, n in counts05), reverse=True)
    counts08_sorted = sorted((n for _, _, n in load_counts(
        COUNTS_08 / "species_counts_all_forests.csv")), reverse=True)
    # Normalize y to the log range 0..5 (1 .. 100000)
    log05 = [math.log10(max(n, 1)) / 5 for n in counts05_sorted]
    log08 = [math.log10(max(n, 1)) / 5 for n in counts08_sorted]

    img = Image.new("RGB", (1000, 580), WHITE)
    draw_text(ImageDraw.Draw(img), (500, 24),
              "Rank-abundance curve (all forests)", 24, bold=True,
              anchor="ma")
    line_plot(
        img, (100, 120, 920, 460),
        [(">= 0.5", log05, C05), (">= 0.8", log08, C08)],
        "", "species rank", "detections (log scale)",
        [0, 1, 2, 3, 4, 5], ["1", "10", "100", "1k", "10k", "100k"],
        x_ticks=[(1, "1"), (100, "100"), (200, "200"), (300, "300"),
                 (400, "400")],
    )
    img.save(FIG_DIR / "fig6_rank_abundance.png")

    print(f"Wrote 6 figures to {FIG_DIR}")
    for path in sorted(FIG_DIR.glob("*.png")):
        print(f"  {path.name}")


if __name__ == "__main__":
    main()
