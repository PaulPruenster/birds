#!/usr/bin/env python3
"""Additional ecological analyses for the by-site (>=0.8) dataset.

Analyses:
  - Indicator species (IndVal, Dufrene & Legendre 1997) with permutation p-values
  - PERMANOVA (Anderson 2001) + PERMDISP on Jaccard distances
  - Within- vs between-forest Jaccard similarity
  - SIMPER-like contributions to Bray-Curtis dissimilarity
  - NODF nestedness (Almeida-Neto et al. 2008) with simple null-model z-score
  - Species accumulation curves by forest type (site-based rarefaction)
  - Dominance/evenness from detection counts
  - Time-of-day activity pattern from raw CSV timestamps (Confidence >= 0.8)

Run:
    python3 report_statistics_conf0.8/by_site/ecological_analyses.py
"""

from __future__ import annotations

import csv
import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
DATA_DIR = ROOT / "analysis_conf0.5" / "new_data"
OUT = BASE_DIR
FIG = BASE_DIR / "figures"

FOREST_KEYS = ["forest_type_i", "forest_type_ii", "forest_type_iii"]
FOREST_LABELS = {
    "forest_type_i": "I (primary forest)",
    "forest_type_ii": "II (older secondary forest)",
    "forest_type_iii": "III (young secondary forest)",
}
FOREST_SHORT = {"forest_type_i": "I primary", "forest_type_ii": "II older secondary", "forest_type_iii": "III young secondary"}
COLORS = {"forest_type_i": "#2ca02c", "forest_type_ii": "#d62728", "forest_type_iii": "#9467bd"}
MIN_CONFIDENCE = 0.8

# Site mapping (same as analyze_report_stats_by_site.py)
SITE_MAPPING = [
    ("site_lb02_la_bolsa_i", "La Bolsa LB02 (I)", "forest_type_i", ["2MA02704", "2MA05140"]),
    ("site_kammwald_i", "Kammwald RF2-A (I)", "forest_type_i", ["2MA03751"]),
    ("site_finca_alexis_i", "Finca Alexis OGF3-B (I)", "forest_type_i", ["2MA04879"]),
    ("site_finca_alderli_i", "Finca Alderli BR01-A (I)", "forest_type_i", ["2MA05072"]),
    ("site_san_miguel_ii", "San Miguel / Finca Marie BR02-B (II)", "forest_type_ii", ["2MA03752"]),
    ("site_finca_mondo_ii", "Finca Mondo VB03-B (II)", "forest_type_ii", ["2MA04892"]),
    ("site_oaf_b_ii", "Hinter Station Höhe Küche OAF-B (II)", "forest_type_ii", ["2MA05116"]),
    ("site_valle_mondo_ii", "Valle Mondo VB03-A (II)", "forest_type_ii", ["2MA05136"]),
    ("site_finca_antonio_iii", "Finca Antonio 22-A (III)", "forest_type_iii", ["2MA02811"]),
    ("site_lb01_la_bolsa_iii", "La Bolsa LB01-A (III)", "forest_type_iii", ["2MA05051"]),
    ("site_eldorado_iii", "Hasienda Eldorado FEL-A/B (III)", "forest_type_iii", ["2MA03552", "2MA05139"]),
]

import sys
sys.path.insert(0, str(ROOT / "analysis_conf0.5"))
from analyze_conf05 import EXCLUDED_SCIENTIFIC_NAMES, FOREST_TYPES  # noqa: E402


def write_csv(name, fieldnames, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader(); w.writerows(rows)


def read_device_rows(device_id: str, forest: str):
    folder = DATA_DIR / dict(FOREST_TYPES)[forest]
    path = folder / f"{device_id}.csv"
    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for raw in csv.DictReader(f):
            try:
                conf = float(raw["Confidence"])
            except (TypeError, ValueError):
                continue
            if conf < MIN_CONFIDENCE:
                continue
            sci = (raw.get("Scientific name") or "").strip()
            if not sci or sci.lower() in EXCLUDED_SCIENTIFIC_NAMES:
                continue
            rows.append({
                "scientific_name": sci,
                "common_name": (raw.get("Common name") or "").strip(),
                "confidence": conf,
                "date": (raw.get("Date") or "").strip(),
                "time": (raw.get("Time") or "").strip(),
            })
    return rows


def load_sites():
    sites = {}
    common = {}
    for site_id, label, forest, devices in SITE_MAPPING:
        counts = Counter()
        hour_counts = Counter()
        for dev in devices:
            for r in read_device_rows(dev, forest):
                counts[r["scientific_name"]] += 1
                if r["common_name"] and not common.get(r["scientific_name"]):
                    common[r["scientific_name"]] = r["common_name"]
                t = r["time"]
                if len(t) >= 2 and t[:2].isdigit():
                    hour_counts[int(t[:2])] += 1
        sites[site_id] = {"label": label, "forest": forest, "devices": devices, "counts": counts, "species": set(counts), "hour_counts": hour_counts}
    return sites, common

def jaccard(a, b):
    inter = len(a & b); union = len(a | b)
    return inter / union if union else 0.0


def distance_matrix(site_ids, sites):
    n = len(site_ids)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i+1, n):
            d = 1 - jaccard(sites[site_ids[i]]["species"], sites[site_ids[j]]["species"])
            D[i, j] = D[j, i] = d
    return D


def permanova(D, groups, n_perm=999, seed=42):
    # Anderson 2001. D is squared? For Jaccard use D^2 as distances squared.
    rng = np.random.default_rng(seed)
    n = D.shape[0]
    D2 = D ** 2
    grp = np.array(groups)
    unique = list(dict.fromkeys(groups))
    # SS_total = 1/n * sum_{i<j} d_ij^2
    ss_total = D2[np.triu_indices(n, 1)].sum() / n
    def ss_within(labels):
        sw = 0.0
        for g in dict.fromkeys(labels):
            idx = np.where(np.array(labels) == g)[0]
            if len(idx) < 2: continue
            sw += D2[np.ix_(idx, idx)][np.triu_indices(len(idx), 1)].sum() / len(idx)
        return sw
    ss_w = ss_within(grp)
    ss_a = ss_total - ss_w
    df_a = len(unique) - 1
    df_w = n - len(unique)
    pseudo_f = (ss_a / df_a) / (ss_w / df_w) if ss_w > 0 else float('inf')
    count = 0
    for _ in range(n_perm):
        perm = rng.permutation(grp)
        swp = ss_within(perm)
        sap = ss_total - swp
        fp = (sap / df_a) / (swp / df_w) if swp > 0 else float('inf')
        if fp >= pseudo_f - 1e-12:
            count += 1
    p = (count + 1) / (n_perm + 1)
    r2 = ss_a / ss_total if ss_total > 0 else 0.0
    return {"pseudo_F": pseudo_f, "p_value": p, "R2": r2, "df_effect": df_a, "df_residual": df_w, "SS_effect": ss_a, "SS_residual": ss_w, "permutations": n_perm}


def permdisp(D, groups, n_perm=999, seed=42):
    # distance to spatial median/centroid in PCoA space; simplified: use mean distance to group centroid via Gower's approach
    rng = np.random.default_rng(seed)
    n = D.shape[0]
    # PCoA
    D2 = D ** 2
    J = np.eye(n) - np.ones((n, n)) / n
    G = -0.5 * J @ D2 @ J
    eigvals, eigvecs = np.linalg.eigh(G)
    order = np.argsort(eigvals)[::-1]
    eigvals = eigvals[order]; eigvecs = eigvecs[:, order]
    pos = eigvals > 1e-10
    coords = eigvecs[:, pos] * np.sqrt(eigvals[pos])
    grp = np.array(groups)
    unique = list(dict.fromkeys(groups))
    def mean_dist_to_centroid(labels):
        dists = []
        for g in dict.fromkeys(labels):
            idx = np.where(np.array(labels) == g)[0]
            centroid = coords[idx].mean(axis=0)
            d = np.sqrt(((coords[idx] - centroid) ** 2).sum(axis=1))
            for val in d: dists.append((g, val))
        return dists
    obs = mean_dist_to_centroid(grp)
    # ANOVA-like F on distances
    def f_stat(dists):
        groups_u = list(dict.fromkeys([g for g,_ in dists]))
        allv = np.array([v for _,v in dists])
        grand = allv.mean()
        ss_b = sum(len([v for g,v in dists if g==gg]) * (np.mean([v for g,v in dists if g==gg]) - grand)**2 for gg in groups_u)
        ss_w = sum(sum((v - np.mean([vv for g,vv in dists if g==gg]))**2 for g,v in dists if g==gg) for gg in groups_u)
        df1 = len(groups_u)-1; df2 = len(allv)-len(groups_u)
        return (ss_b/df1)/(ss_w/df2) if ss_w>0 else float('inf')
    F_obs = f_stat(obs)
    count=0
    all_labels = [g for g,_ in obs]
    for _ in range(n_perm):
        perm = rng.permutation(grp)
        perm_dists = mean_dist_to_centroid(perm)
        if f_stat(perm_dists) >= F_obs - 1e-12: count += 1
    p = (count+1)/(n_perm+1)
    # group dispersions
    disp = {}
    for g in unique:
        idx = np.where(grp == g)[0]
        centroid = coords[idx].mean(axis=0)
        d = np.sqrt(((coords[idx] - centroid) ** 2).sum(axis=1))
        disp[g] = {"mean_distance_to_centroid": float(d.mean()), "n": int(len(idx))}
    return {"F": F_obs, "p_value": p, "permutations": n_perm, "group_dispersion": disp}


def indval(sites, common_names, n_perm=999, seed=42):
    rng = np.random.default_rng(seed)
    site_ids = list(sites.keys())
    forests = [sites[s]["forest"] for s in site_ids]
    unique_forests = FOREST_KEYS
    all_species = sorted(set().union(*(sites[s]["species"] for s in site_ids)))
    rows = []
    for sci in all_species:
        pres = np.array([1 if sci in sites[s]["species"] else 0 for s in site_ids])
        counts = np.array([sites[s]["counts"].get(sci, 0) for s in site_ids])
        best_iv = 0.0; best_group = ""; best_A=0.0; best_B=0.0
        for g in unique_forests:
            idx = np.where(np.array(forests) == g)[0]
            other = np.where(np.array(forests) != g)[0]
            # specificity A = mean abundance in group / sum of mean abundances across groups
            mean_in = counts[idx].mean()
            mean_out = counts[other].mean() if len(other) else 0.0
            A = mean_in / (mean_in + mean_out) if (mean_in + mean_out) > 0 else 0.0
            # fidelity B = proportion of sites in group where present
            B = pres[idx].mean()
            iv = A * B
            if iv > best_iv:
                best_iv, best_group, best_A, best_B = iv, g, A, B
        # permutation test
        count = 0
        for _ in range(n_perm):
            perm = rng.permutation(forests)
            ivp_best = 0.0
            for g in unique_forests:
                idx = np.where(perm == g)[0]; other = np.where(perm != g)[0]
                mean_in = counts[idx].mean(); mean_out = counts[other].mean() if len(other) else 0.0
                A = mean_in / (mean_in + mean_out) if (mean_in + mean_out) > 0 else 0.0
                B = pres[idx].mean(); ivp = A*B
                if ivp > ivp_best: ivp_best = ivp
            if ivp_best >= best_iv - 1e-12: count += 1
        p = (count+1)/(n_perm+1)
        rows.append({"scientific_name": sci, "common_name": common_names.get(sci, ""), "best_forest": best_group,
                     "IndVal": round(best_iv,4), "specificity_A": round(best_A,4), "fidelity_B": round(best_B,4),
                     "p_value": round(p,4), "significant_0.05": "yes" if p < 0.05 else "no",
                     "sites_present": int(pres.sum()), "total_detections": int(counts.sum())})
    rows.sort(key=lambda r: (-r["IndVal"], r["p_value"], r["scientific_name"]))
    return rows

def simper_bray_curtis(sites):
    # SIMPER-like on relative abundances (detections) within forest groups
    # contribution of each species to average Bray-Curtis dissimilarity between groups
    groups = {k: [s for s in sites.values() if s["forest"] == k] for k in FOREST_KEYS}
    all_species = sorted(set().union(*(s["species"] for s in sites.values())))
    rows = []
    for fa, fb in combinations(FOREST_KEYS, 2):
        ga, gb = groups[fa], groups[fb]
        # average Bray-Curtis between all cross-group site pairs
        contribs = Counter()
        n_pairs = 0
        total_bc = 0.0
        for sa in ga:
            for sb in gb:
                n_pairs += 1
                # relative abundances
                suma = sum(sa["counts"].values()); sumb = sum(sb["counts"].values())
                bc_sum = 0.0
                for sp in all_species:
                    pa = sa["counts"].get(sp,0)/suma if suma else 0.0
                    pb = sb["counts"].get(sp,0)/sumb if sumb else 0.0
                    c = abs(pa-pb)
                    contribs[sp] += c
                    bc_sum += c
                # Bray-Curtis = sum|p-q| / (sum(p)+sum(q)) = sum|p-q|/2
                total_bc += bc_sum/2
        if n_pairs == 0: continue
        mean_bc = total_bc / n_pairs
        # normalize contributions
        # contribution per species to mean BC: (sum abs(pa-pb)/2)/n_pairs
        items = []
        for sp in all_species:
            c = (contribs[sp]/2) / n_pairs
            items.append((sp,c))
        items.sort(key=lambda x: -x[1])
        cum = 0.0
        for sp,c in items:
            cum += c
            rows.append({"forest_a": fa, "forest_b": fb, "scientific_name": sp, "mean_contribution": round(c,6),
                         "contribution_pct": round(c/mean_bc*100,3) if mean_bc else 0.0,
                         "cumulative_pct": round(cum/mean_bc*100,3) if mean_bc else 0.0,
                         "mean_bray_curtis": round(mean_bc,6)})
    return rows


def nodf(site_ids, sites):
    # NODF based on incidence matrix (sites x species), Almeida-Neto et al. 2008
    species = sorted(set().union(*(sites[s]["species"] for s in site_ids)))
    if not species or not site_ids: return 0.0, 0.0, 0.0
    mat = np.array([[1 if sp in sites[s]["species"] else 0 for sp in species] for s in site_ids], dtype=int)
    # sort by decreasing fill
    row_order = np.argsort(-mat.sum(axis=1))
    col_order = np.argsort(-mat.sum(axis=0))
    m = mat[np.ix_(row_order, col_order)]
    nrows, ncols = m.shape
    row_sums = m.sum(axis=1); col_sums = m.sum(axis=0)

    def pair_nodf(v1, v2, s1, s2):
        # v2 is the poorer row/col
        if s1 <= s2 or s2 == 0: return None
        overlap = np.sum((v1 == 1) & (v2 == 1))
        return overlap / s2 * 100

    row_vals = []
    for i in range(nrows):
        for j in range(i+1, nrows):
            v = pair_nodf(m[i], m[j], row_sums[i], row_sums[j])
            if v is not None: row_vals.append(v)
    col_vals = []
    mt = m.T
    for i in range(ncols):
        for j in range(i+1, ncols):
            v = pair_nodf(mt[i], mt[j], col_sums[i], col_sums[j])
            if v is not None: col_vals.append(v)
    nodf_rows = np.mean(row_vals) if row_vals else 0.0
    nodf_cols = np.mean(col_vals) if col_vals else 0.0
    all_vals = row_vals + col_vals
    nodf_total = np.mean(all_vals) if all_vals else 0.0
    return nodf_total, nodf_rows, nodf_cols, m, species


def nodf_null_z(site_ids, sites, n_perm=200, seed=42):
    rng = np.random.default_rng(seed)
    obs, obs_r, obs_c, m, species = nodf(site_ids, sites)
    nrows, ncols = m.shape
    row_sums = m.sum(axis=1)
    nulls = []
    for _ in range(n_perm):
        # fixed row sums, random columns
        mr = np.zeros_like(m)
        for i in range(nrows):
            cols = rng.choice(ncols, size=row_sums[i], replace=False)
            mr[i, cols] = 1
        # compute NODF on mr
        row_order = np.argsort(-mr.sum(axis=1)); col_order = np.argsort(-mr.sum(axis=0))
        ms = mr[np.ix_(row_order, col_order)]
        rs = ms.sum(axis=1); cs = ms.sum(axis=0)
        vals = []
        for i in range(nrows):
            for j in range(i+1,nrows):
                if rs[i] > rs[j] and rs[j] > 0:
                    vals.append(np.sum((ms[i]==1)&(ms[j]==1))/rs[j]*100)
        mt = ms.T
        for i in range(ncols):
            for j in range(i+1,ncols):
                if cs[i] > cs[j] and cs[j] > 0:
                    vals.append(np.sum((mt[i]==1)&(mt[j]==1))/cs[j]*100)
        nulls.append(np.mean(vals) if vals else 0.0)
    nulls = np.array(nulls)
    z = (obs - nulls.mean()) / nulls.std() if nulls.std() > 0 else 0.0
    p = (np.sum(nulls >= obs) + 1) / (len(nulls) + 1)
    return {"NODF": obs, "NODF_rows": obs_r, "NODF_cols": obs_c, "null_mean": float(nulls.mean()), "null_sd": float(nulls.std()), "z": float(z), "p_value": float(p), "n_perm": n_perm}


def accumulation(sites, n_perm=500, seed=42):
    rng = np.random.default_rng(seed)
    rows = []
    for forest in FOREST_KEYS:
        site_ids = [sid for sid,s in sites.items() if s["forest"] == forest]
        max_n = len(site_ids)
        for k in range(1, max_n+1):
            vals = []
            for _ in range(n_perm):
                sample = rng.choice(site_ids, size=k, replace=False)
                sp = set()
                for sid in sample: sp |= sites[sid]["species"]
                vals.append(len(sp))
            vals = np.array(vals)
            rows.append({"forest_type": forest, "forest_label": FOREST_LABELS[forest], "n_sites": k,
                         "mean_species": round(float(vals.mean()),2), "sd_species": round(float(vals.std()),2),
                         "min_species": int(vals.min()), "max_species": int(vals.max())})
    return rows


def dominance_evenness(sites):
    rows = []
    for forest in FOREST_KEYS:
        counts = Counter()
        for s in sites.values():
            if s["forest"] == forest: counts.update(s["counts"])
        total = sum(counts.values())
        if total == 0: continue
        props = np.array([c/total for c in counts.values()])
        shannon = -np.sum(props * np.log(props))
        simpson = 1 - np.sum(props**2)
        evenness = shannon / math.log(len(counts)) if len(counts) > 1 else 0.0
        berger_parker = max(props)
        top5 = sum(sorted(props, reverse=True)[:5])
        rows.append({"forest_type": forest, "forest_label": FOREST_LABELS[forest], "n_species": len(counts),
                     "total_detections": total, "shannon_H": round(float(shannon),4),
                     "pielou_evenness_J": round(float(evenness),4), "simpson_1_minus_D": round(float(simpson),4),
                     "berger_parker_dominance": round(float(berger_parker),4), "top5_share": round(float(top5),4)})
    return rows

def time_of_day(sites):
    rows = []
    for forest in FOREST_KEYS:
        hourly = Counter()
        for s in sites.values():
            if s["forest"] == forest:
                hourly.update(s["hour_counts"])
        total = sum(hourly.values())
        for h in range(24):
            rows.append({"forest_type": forest, "forest_label": FOREST_LABELS[forest], "hour": h,
                         "detections": hourly.get(h,0), "share": round(hourly.get(h,0)/total,6) if total else 0.0})
    return rows


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    sites, common_names = load_sites()
    site_ids = list(sites.keys())
    groups = [sites[s]["forest"] for s in site_ids]
    D = distance_matrix(site_ids, sites)

    # PERMANOVA / PERMDISP
    perm = permanova(D, groups, n_perm=999, seed=42)
    disp = permdisp(D, groups, n_perm=999, seed=42)
    test_rows = [
        {"test":"PERMANOVA (Jaccard)","metric":"pseudo_F","value":round(perm["pseudo_F"],4)},
        {"test":"PERMANOVA (Jaccard)","metric":"R2","value":round(perm["R2"],4)},
        {"test":"PERMANOVA (Jaccard)","metric":"p_value","value":round(perm["p_value"],4)},
        {"test":"PERMANOVA (Jaccard)","metric":"df_effect","value":perm["df_effect"]},
        {"test":"PERMANOVA (Jaccard)","metric":"df_residual","value":perm["df_residual"]},
        {"test":"PERMANOVA (Jaccard)","metric":"permutations","value":perm["permutations"]},
        {"test":"PERMDISP (Jaccard)","metric":"F","value":round(disp["F"],4)},
        {"test":"PERMDISP (Jaccard)","metric":"p_value","value":round(disp["p_value"],4)},
        {"test":"PERMDISP (Jaccard)","metric":"permutations","value":disp["permutations"]},
    ]
    for g, v in disp["group_dispersion"].items():
        test_rows.append({"test":"PERMDISP (Jaccard)","metric":f"mean_distance_to_centroid_{g}","value":round(v["mean_distance_to_centroid"],4)})
    write_csv("permanova_permdisp.csv", ["test","metric","value"], test_rows)

    # within vs between
    wb_rows = []
    for i in range(len(site_ids)):
        for j in range(i+1,len(site_ids)):
            si, sj = site_ids[i], site_ids[j]
            sim = jaccard(sites[si]["species"], sites[sj]["species"])
            same = sites[si]["forest"] == sites[sj]["forest"]
            wb_rows.append({"site_a": si, "site_b": sj, "forest_a": sites[si]["forest"], "forest_b": sites[sj]["forest"],
                            "comparison": "within_forest" if same else "between_forest", "jaccard_similarity": round(sim,4)})
    write_csv("within_between_jaccard.csv", list(wb_rows[0].keys()), wb_rows)
    # summary
    summary_wb = []
    for comp in ["within_forest","between_forest"]:
        vals = [r["jaccard_similarity"] for r in wb_rows if r["comparison"] == comp]
        summary_wb.append({"comparison": comp, "n_pairs": len(vals), "mean_jaccard": round(float(np.mean(vals)),4),
                           "sd_jaccard": round(float(np.std(vals, ddof=1)),4) if len(vals)>1 else 0.0,
                           "min": round(min(vals),4), "max": round(max(vals),4)})
    # also per forest-pair
    for fa,fb in combinations(FOREST_KEYS,2):
        vals = [r["jaccard_similarity"] for r in wb_rows if set([r["forest_a"],r["forest_b"]])==set([fa,fb])]
        summary_wb.append({"comparison": f"between_{fa}_vs_{fb}", "n_pairs": len(vals), "mean_jaccard": round(float(np.mean(vals)),4),
                           "sd_jaccard": round(float(np.std(vals, ddof=1)),4) if len(vals)>1 else 0.0,
                           "min": round(min(vals),4), "max": round(max(vals),4)})
    for f in FOREST_KEYS:
        vals = [r["jaccard_similarity"] for r in wb_rows if r["comparison"]=="within_forest" and r["forest_a"]==f]
        summary_wb.append({"comparison": f"within_{f}", "n_pairs": len(vals), "mean_jaccard": round(float(np.mean(vals)),4) if vals else None,
                           "sd_jaccard": round(float(np.std(vals, ddof=1)),4) if len(vals)>1 else (0.0 if len(vals)==1 else None),
                           "min": round(min(vals),4) if vals else None, "max": round(max(vals),4) if vals else None})
    write_csv("within_between_jaccard_summary.csv", list(summary_wb[0].keys()), summary_wb)

    # IndVal
    ind = indval(sites, common_names, n_perm=999, seed=42)
    write_csv("indicator_species_indval.csv", list(ind[0].keys()), ind)
    sig = [r for r in ind if r["significant_0.05"]=="yes" and r["IndVal"]>=0.5]
    write_csv("indicator_species_significant.csv", list(ind[0].keys()), sig)

    # SIMPER
    simp = simper_bray_curtis(sites)
    write_csv("simper_bray_curtis.csv", list(simp[0].keys()), simp)
    # top 10 per pair
    top_simp = []
    for fa,fb in combinations(FOREST_KEYS,2):
        pair = [r for r in simp if r["forest_a"]==fa and r["forest_b"]==fb][:10]
        top_simp.extend(pair)
    write_csv("simper_top10_per_pair.csv", list(simp[0].keys()), top_simp)

    # NODF
    nodf_res = nodf_null_z(site_ids, sites, n_perm=500, seed=42)
    write_csv("nestedness_nodf.csv", ["metric","value"], [{"metric":k,"value":round(v,4) if isinstance(v,float) else v} for k,v in nodf_res.items()])

    # Accumulation
    acc = accumulation(sites, n_perm=500, seed=42)
    write_csv("species_accumulation.csv", list(acc[0].keys()), acc)

    # Dominance/evenness
    dom = dominance_evenness(sites)
    write_csv("dominance_evenness.csv", list(dom[0].keys()), dom)

    # Time of day
    tod = time_of_day(sites)
    write_csv("time_of_day_detections.csv", list(tod[0].keys()), tod)

    # Figures
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    # within vs between
    fig,ax = plt.subplots(figsize=(7,5))
    groups_box = []
    labels_box = []
    for comp,label in [("within_forest","within forest"),("between_forest","between forest")]:
        groups_box.append([r["jaccard_similarity"] for r in wb_rows if r["comparison"]==comp])
        labels_box.append(label)
    ax.boxplot(groups_box, tick_labels=labels_box, patch_artist=True, showmeans=True)
    ax.set_ylabel('Jaccard similarity (sites)'); ax.set_title('Within- vs between-forest similarity (by site)')
    ax.grid(axis='y',alpha=0.25)
    fig.tight_layout(); fig.savefig(FIG/'fig6_within_between_jaccard.png', dpi=150, bbox_inches='tight'); plt.close(fig)

    # accumulation
    fig,ax = plt.subplots(figsize=(7,5))
    for forest in FOREST_KEYS:
        sub=[r for r in acc if r['forest_type']==forest]
        x=[r['n_sites'] for r in sub]; y=[r['mean_species'] for r in sub]
        sd=[r['sd_species'] for r in sub]
        ax.plot(x,y,marker='o',color=COLORS[forest],label=FOREST_SHORT[forest])
        ax.fill_between(x,[y[i]-sd[i] for i in range(len(y))],[y[i]+sd[i] for i in range(len(y))],color=COLORS[forest],alpha=0.15)
    ax.set_xlabel('Number of sites'); ax.set_ylabel('Cumulative species (mean ± SD)')
    ax.set_title('Species accumulation by forest type (site-based)')
    ax.legend(); ax.grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(FIG/'fig7_species_accumulation.png', dpi=150, bbox_inches='tight'); plt.close(fig)

    # time of day
    fig,ax = plt.subplots(figsize=(9,4.5))
    for forest in FOREST_KEYS:
        sub=[r for r in tod if r['forest_type']==forest]
        ax.plot([r['hour'] for r in sub],[r['share']*100 for r in sub],marker='o',markersize=3,color=COLORS[forest],label=FOREST_SHORT[forest])
    ax.set_xlabel('Hour of day'); ax.set_ylabel('Share of detections (%)')
    ax.set_title('Time-of-day distribution of detections (Confidence >= 0.8)')
    ax.set_xticks(range(0,24,2)); ax.legend(); ax.grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(FIG/'fig8_time_of_day.png', dpi=150, bbox_inches='tight'); plt.close(fig)

    # dominance rank-abundance
    fig,ax = plt.subplots(figsize=(8,5))
    for forest in FOREST_KEYS:
        counts = Counter()
        for s in sites.values():
            if s["forest"]==forest: counts.update(s["counts"])
        total=sum(counts.values())
        props=sorted([c/total*100 for c in counts.values()], reverse=True)
        ax.plot(range(1,len(props)+1), props, color=COLORS[forest], label=FOREST_SHORT[forest])
    ax.set_xlabel('Species rank'); ax.set_ylabel('Share of detections (%)')
    ax.set_title('Rank-abundance (detection share) by forest type')
    ax.set_yscale('log'); ax.legend(); ax.grid(alpha=0.25, which='both')
    fig.tight_layout(); fig.savefig(FIG/'fig9_rank_abundance.png', dpi=150, bbox_inches='tight'); plt.close(fig)

    print('PERMANOVA:', perm)
    print('PERMDISP:', {k:v for k,v in disp.items() if k!='group_dispersion'})
    for g,v in disp['group_dispersion'].items(): print('  dispersion', g, v)
    print('NODF:', nodf_res)
    print('Indicator species significant (p<0.05, IndVal>=0.5):', len(sig))
    print('Wrote outputs to', OUT)

if __name__ == '__main__':
    main()
