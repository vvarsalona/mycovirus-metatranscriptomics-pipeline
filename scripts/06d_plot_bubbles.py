#!/usr/bin/env python3
"""
Stage 06d: reproduce the paper's Fig 1 / Fig 2 style bubble charts --
virus x pool grid, dot size/color scaled to log10(mapped reads), split
into Spain pools (Fig 1) and Italy pools (Fig 2), ordered by the paper's
geography call (shared / Spain-only / Italy-only).

Input: results/06_abundance/read_counts_per_virus.tsv, config/pools.tsv,
       results/06_abundance/presence_absence.tsv (for geography ordering)
Output: results/06_abundance/fig1_spain_bubble.png
        results/06_abundance/fig2_italy_bubble.png
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
OUT_DIR = ROOT / "results" / "06_abundance"
COUNTS_TSV = OUT_DIR / "read_counts_per_virus.tsv"
PRESENCE_TSV = OUT_DIR / "presence_absence.tsv"
POOLS_TSV = ROOT / "config" / "pools.tsv"
PRESENCE_THRESHOLD = 500


def load_pool_region():
    region = {}
    with open(POOLS_TSV) as fh:
        next(fh)
        for line in fh:
            f = line.rstrip("\n").split("\t")
            region[f[3]] = f[4]
    return region


def load_counts():
    with open(COUNTS_TSV) as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader)
        pools = header[2:]
        rows = []
        for r in reader:
            vid, vname = r[0], r[1]
            counts = {p: int(c) for p, c in zip(pools, r[2:])}
            rows.append((vid, vname, counts))
    return pools, rows


def load_geography_order():
    order = {}
    with open(PRESENCE_TSV) as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            order[row["virus_id"]] = row["geography_observed"]
    return order


def plot_region(rows, pools_for_region, region_name, geo_order, out_path):
    # keep only viruses present (>threshold) in at least one pool of this region
    region_rows = []
    for vid, vname, counts in rows:
        if any(counts[p] > PRESENCE_THRESHOLD for p in pools_for_region):
            region_rows.append((vid, vname, counts))

    geo_rank = {"shared": 0, "Spain-only": 1, "Italy-only": 1}
    region_rows.sort(key=lambda r: (geo_rank.get(geo_order.get(r[0]), 2), r[1]))

    n_virus = len(region_rows)
    n_pool = len(pools_for_region)
    if n_virus == 0:
        print(f"No viruses pass threshold for {region_name}; skipping plot")
        return

    fig_h = max(4, 0.22 * n_virus + 1.5)
    fig_w = max(6, 0.35 * n_pool + 3)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    xs, ys, sizes, colors = [], [], [], []
    for yi, (vid, vname, counts) in enumerate(region_rows):
        for xi, pool in enumerate(pools_for_region):
            reads = counts[pool]
            if reads <= PRESENCE_THRESHOLD:
                continue
            log_reads = math.log10(reads + 1)
            xs.append(xi)
            ys.append(yi)
            sizes.append(20 + 40 * log_reads)
            colors.append(log_reads)

    sc = ax.scatter(xs, ys, s=sizes, c=colors, cmap="viridis", alpha=0.85,
                     edgecolors="black", linewidths=0.3)
    ax.set_xticks(range(n_pool))
    ax.set_xticklabels(pools_for_region, rotation=90, fontsize=7)
    ax.set_yticks(range(n_virus))
    ax.set_yticklabels([v[1] for v in region_rows], fontsize=7)
    ax.set_xlim(-0.5, n_pool - 0.5)
    ax.set_ylim(-0.5, n_virus - 0.5)
    ax.invert_yaxis()
    ax.set_title(f"Virus abundance by pool -- {region_name} "
                 f"(mapped reads > {PRESENCE_THRESHOLD}, bwa mem vs curated set)")
    cbar = fig.colorbar(sc, ax=ax, shrink=0.6)
    cbar.set_label("log10(mapped reads + 1)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"wrote {out_path} ({n_virus} viruses x {n_pool} pools)")


def main():
    region = load_pool_region()
    pools, rows = load_counts()
    geo_order = load_geography_order()

    spain_pools = [p for p in pools if region.get(p) == "Spain"]
    italy_pools = [p for p in pools if region.get(p) == "Italy"]

    plot_region(rows, spain_pools, "Spain pools (Fig 1 style)", geo_order,
                OUT_DIR / "fig1_spain_bubble.png")
    plot_region(rows, italy_pools, "Italy pools (Fig 2 style)", geo_order,
                OUT_DIR / "fig2_italy_bubble.png")


if __name__ == "__main__":
    main()
