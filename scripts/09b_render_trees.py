#!/usr/bin/env python3
"""
Stage 09b: render each clade's rooted IQ-TREE treefile to PDF (CLAUDE.md's
"definition of done" asks for phylogenies as treefiles + PDF/SVG).
Our own curated tips (OUR__ prefix) are colored red and bold; reference
tips (REF__ prefix) are plain black.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from Bio import Phylo
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
TREES = ROOT / "results" / "07_phylogeny" / "trees"

CLADES = [
    "mitovirus_botourmia", "narna_levi", "ssRNA_misc", "ssRNA_neg",
    "dsRNA_partiti", "dsRNA_toti_quad", "ssDNA", "hypovirus_fusarivirus",
]


def label_func(clade):
    if clade.name is None:
        return None
    # shorten OUR__VG0001|Botrytis_cinerea_..._virus_1|clade -> VG0001 Botrytis...
    parts = clade.name.split("|")
    if len(parts) >= 2:
        tag = parts[0]
        name = parts[1].replace("_", " ")
        if tag.startswith("OUR__"):
            return f"* {tag[5:]} {name}"
        elif tag.startswith("REF__"):
            return f"{tag[5:]} {name}"
    return clade.name


def render(clade_name):
    treefile = TREES / f"{clade_name}.rooted.treefile"
    if not treefile.exists():
        print(f"skip {clade_name}: no rooted treefile")
        return
    tree = Phylo.read(str(treefile), "newick")
    n_tips = tree.count_terminals()
    fig_h = max(6, n_tips * 0.22)
    fig = plt.figure(figsize=(12, fig_h))
    ax = fig.add_subplot(1, 1, 1)

    def branch_color(clade):
        if clade.name and clade.name.startswith("OUR__"):
            return "red"
        return "black"

    Phylo.draw(
        tree, axes=ax, label_func=label_func, do_show=False,
        label_colors=lambda name: "red" if name and name.startswith("*") else "black",
    )
    ax.set_title(f"{clade_name}  (n={n_tips} tips; * = our curated sequence)")
    out_pdf = TREES / f"{clade_name}.rendered.pdf"
    out_svg = TREES / f"{clade_name}.rendered.svg"
    fig.tight_layout()
    fig.savefig(out_pdf)
    fig.savefig(out_svg)
    plt.close(fig)
    print(f"rendered {clade_name}: {n_tips} tips -> {out_pdf.name}, {out_svg.name}")


if __name__ == "__main__":
    for c in CLADES:
        render(c)
