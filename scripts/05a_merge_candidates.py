#!/usr/bin/env python3
"""
Stage 05a: merge Stage 04's two screens (BLASTn-vs-paper-viruses, DIAMOND-vs-nr)
into one candidate-contig table per pool, and extract each pool's candidate
contigs into a FASTA for downstream dereplication/clustering.

A contig is a Stage 05 candidate if either:
  (a) it has a BLASTn hit against the paper's own 92/109 reference mycoviruses, OR
  (b) its DIAMOND-vs-nr hits include at least one row whose subject scientific
      name (sscinames) matches /virus/i (word-boundary), i.e. nr itself calls
      the best-matching organism a virus.

For each candidate we also record whether the single BEST nr hit overall
(highest bitscore among all nr hit lines for that contig) is itself viral,
or whether the viral signal is only a secondary/weaker hit -- the latter
is flagged for manual review (CLAUDE.md Stage 04 step 3: separate real
viruses from host sequence / endogenized viral elements).

v2 fix (2026-12-01): the original (b) check applied /virus/i to the RAW
sscinames field, which can be a ';'-joined list of every organism tagged
to an identical/near-identical database sequence (sometimes thousands of
names for a ubiquitous element) -- and, separately, some of those names
are synthetic cloning-vector/construct names that happen to be named
after a virus (e.g. "Baculovirus expression vector pLM", "lentivirus
vector pLV...") without being an actual virus hit. extract_real_virus_name()
now splits on ';' and explicitly excludes vector/construct/plasmid/
synthetic names, keeping only a genuine single virus organism name (or
None if nothing survives the filter). Caught via a downstream group named
after an entire 143,215-character garbage string of bacterial/vector
names -- see docs/STAGE05_nr_virus_name_fix_2026-12-01.md.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
POOLS_TSV = ROOT / "config" / "pools.tsv"
PAPER_DIR = ROOT / "results" / "04_viral_id"
NR_DIR = ROOT / "results" / "04_viral_id_nr"
ASSEMBLY_DIR = ROOT / "results" / "assemblies"
OUT_DIR = ROOT / "results" / "05_curation"
OUT_DIR.mkdir(parents=True, exist_ok=True)

VIRUS_RE = re.compile(r"\bvirus\b", re.IGNORECASE)
NON_BIOLOGICAL_RE = re.compile(
    r"\b(?:vector|construct|plasmid|clone|cloning|synthetic)\b", re.IGNORECASE)


def extract_real_virus_name(sscinames):
    """First genuine virus organism name in a (possibly ';'-joined)
    sscinames field, or None if every virus-looking entry is actually a
    synthetic cloning vector/construct named after a virus."""
    for name in sscinames.split(";"):
        name = name.strip()
        if name and VIRUS_RE.search(name) and not NON_BIOLOGICAL_RE.search(name):
            return name
    return None


def first_name(sscinames):
    """First name in a (possibly ';'-joined) sscinames field, for display
    only -- avoids writing enormous multi-thousand-name blobs into TSVs."""
    return sscinames.split(";", 1)[0].strip()

PAPER_COLS = ["qseqid","sseqid","pident","length","mismatch","gapopen",
              "qstart","qend","sstart","send","evalue","bitscore","qlen","slen","stitle"]
NR_COLS = ["qseqid","sseqid","pident","length","mismatch","gapopen",
           "qstart","qend","sstart","send","evalue","bitscore","qlen","slen",
           "staxids","sscinames","sskingdoms","stitle"]


def read_tsv(path, cols):
    with open(path) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            fields = line.split("\t")
            if len(fields) != len(cols):
                continue
            yield dict(zip(cols, fields))


def best_paper_hit(path):
    """Per contig: lowest-evalue / highest-bitscore paper-virus hit."""
    best = {}
    for row in read_tsv(path, PAPER_COLS):
        q = row["qseqid"]
        bs = float(row["bitscore"])
        if q not in best or bs > float(best[q]["bitscore"]):
            best[q] = row
    return best


def nr_hits_by_contig(path):
    by_contig = {}
    for row in read_tsv(path, NR_COLS):
        by_contig.setdefault(row["qseqid"], []).append(row)
    return by_contig


def pick_best(rows):
    return max(rows, key=lambda r: float(r["bitscore"]))


def main():
    with open(POOLS_TSV) as fh:
        next(fh)  # header
        pools = []
        for line in fh:
            fields = line.rstrip("\n").split("\t")
            pool = fields[3]
            pools.append(pool)

    summary_rows = []
    for pool in pools:
        paper_path = PAPER_DIR / f"{pool}_vs_paper_viruses.tsv"
        nr_path = NR_DIR / f"{pool}_vs_nr.tsv"
        assembly_path = ASSEMBLY_DIR / f"{pool}_Trinity.fasta"

        paper_best = best_paper_hit(paper_path) if paper_path.exists() else {}
        nr_by_contig = nr_hits_by_contig(nr_path) if nr_path.exists() else {}

        candidates = {}  # contig_id -> record dict

        for q, row in paper_best.items():
            candidates[q] = {
                "pool": pool, "contig_id": q, "qlen": row["qlen"],
                "paper_hit": "1", "paper_pident": row["pident"],
                "paper_evalue": row["evalue"], "paper_stitle": row["stitle"],
                "nr_viral_hit": "0", "nr_viral_pident": "", "nr_viral_evalue": "",
                "nr_viral_scientific_name": "",
                "nr_best_overall_scientific_name": "", "nr_best_overall_evalue": "",
                "best_hit_is_viral": "",
            }

        for q, rows in nr_by_contig.items():
            viral_rows = []
            for r in rows:
                clean_name = extract_real_virus_name(r["sscinames"])
                if clean_name:
                    viral_rows.append((r, clean_name))
            if not viral_rows and q not in candidates:
                continue  # not a candidate via either screen

            best_overall = pick_best(rows)
            rec = candidates.get(q)
            if rec is None:
                rec = {
                    "pool": pool, "contig_id": q, "qlen": rows[0]["qlen"],
                    "paper_hit": "0", "paper_pident": "", "paper_evalue": "", "paper_stitle": "",
                }
                candidates[q] = rec

            rec["nr_best_overall_scientific_name"] = first_name(best_overall["sscinames"])
            rec["nr_best_overall_evalue"] = best_overall["evalue"]

            if viral_rows:
                best_viral, best_viral_name = max(viral_rows, key=lambda x: float(x[0]["bitscore"]))
                rec["nr_viral_hit"] = "1"
                rec["nr_viral_pident"] = best_viral["pident"]
                rec["nr_viral_evalue"] = best_viral["evalue"]
                rec["nr_viral_scientific_name"] = best_viral_name
                rec["best_hit_is_viral"] = "1" if best_overall is best_viral else "0"
            else:
                rec.setdefault("nr_viral_hit", "0")
                rec.setdefault("nr_viral_pident", "")
                rec.setdefault("nr_viral_evalue", "")
                rec.setdefault("nr_viral_scientific_name", "")
                rec["best_hit_is_viral"] = "0"

        # write per-pool candidate table
        out_tsv = OUT_DIR / f"{pool}_candidates.tsv"
        fieldnames = ["pool","contig_id","qlen","paper_hit","paper_pident","paper_evalue",
                      "paper_stitle","nr_viral_hit","nr_viral_pident","nr_viral_evalue",
                      "nr_viral_scientific_name","nr_best_overall_scientific_name",
                      "nr_best_overall_evalue","best_hit_is_viral"]
        with open(out_tsv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fieldnames, delimiter="\t")
            w.writeheader()
            for rec in candidates.values():
                w.writerow(rec)

        # extract candidate contigs' sequences from the pool's Trinity assembly
        wanted = set(candidates.keys())
        out_fasta = OUT_DIR / f"{pool}_candidates.fasta"
        n_written = 0
        if assembly_path.exists() and wanted:
            with open(assembly_path) as fin, open(out_fasta, "w") as fout:
                write_this = False
                for line in fin:
                    if line.startswith(">"):
                        name = line[1:].split()[0]
                        write_this = name in wanted
                        if write_this:
                            n_written += 1
                    if write_this:
                        fout.write(line)
        else:
            out_fasta.write_text("")

        n_paper_only = sum(1 for r in candidates.values() if r["paper_hit"] == "1" and r["nr_viral_hit"] == "0")
        n_nr_only = sum(1 for r in candidates.values() if r["paper_hit"] == "0" and r["nr_viral_hit"] == "1")
        n_both = sum(1 for r in candidates.values() if r["paper_hit"] == "1" and r["nr_viral_hit"] == "1")
        n_ambiguous = sum(1 for r in candidates.values() if r.get("best_hit_is_viral") == "0" and r["nr_viral_hit"] == "1")

        summary_rows.append((pool, len(candidates), n_paper_only, n_nr_only, n_both, n_ambiguous, n_written))
        print(f"pool={pool} candidates={len(candidates)} paper_only={n_paper_only} "
              f"nr_only={n_nr_only} both={n_both} ambiguous_top_hit_nonviral={n_ambiguous} "
              f"fasta_written={n_written}")

    total_candidates = sum(r[1] for r in summary_rows)
    total_paper_only = sum(r[2] for r in summary_rows)
    total_nr_only = sum(r[3] for r in summary_rows)
    total_both = sum(r[4] for r in summary_rows)
    total_ambiguous = sum(r[5] for r in summary_rows)
    print(f"TOTAL candidates={total_candidates} paper_only={total_paper_only} "
          f"nr_only={total_nr_only} both={total_both} ambiguous_top_hit_nonviral={total_ambiguous}")


if __name__ == "__main__":
    main()
