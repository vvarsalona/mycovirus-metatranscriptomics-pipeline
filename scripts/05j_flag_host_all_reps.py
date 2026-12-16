#!/usr/bin/env python3
"""
Stage 05j: like 05h, but applied to ALL 1,568 within-pool representatives
(not just the 725 old same-sequence-cluster reps) so the new reference-
anchored grouping (05i) has a host/EVE flag available for every member of
every group, not just one representative per old group.
"""
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
BLAST_TSV = CURATION_DIR / "all_representatives_vs_bcinerea_genome.tsv"
OUT_TSV = CURATION_DIR / "all_representatives_hostflag.tsv"

PIDENT_THRESHOLD = 95.0
QCOVS_THRESHOLD = 80.0

COLS = ["qseqid","sseqid","pident","length","mismatch","gapopen","qstart","qend",
        "sstart","send","evalue","bitscore","qlen","slen","qcovs","stitle"]


def main():
    best_hit = {}
    with open(BLAST_TSV) as fh:
        for line in fh:
            fields = line.rstrip("\n").split("\t")
            if len(fields) != len(COLS):
                continue
            row = dict(zip(COLS, fields))
            q = row["qseqid"]
            pident = float(row["pident"])
            qcovs = float(row["qcovs"])
            if q not in best_hit or pident > best_hit[q][0]:
                best_hit[q] = (pident, qcovs)

    meta = CURATION_DIR / "all_representatives_meta.tsv"
    n_flagged = 0
    n_total = 0
    with open(meta) as fin, open(OUT_TSV, "w") as fout:
        next(fin)
        fout.write("global_id\tbcinerea_genome_pident\tbcinerea_genome_qcovs\tlikely_host_or_eve\n")
        for line in fin:
            gid = line.split("\t")[0]
            n_total += 1
            hit = best_hit.get(gid)
            if hit is None:
                fout.write(f"{gid}\tNA\tNA\t0\n")
                continue
            pident, qcovs = hit
            flagged = 1 if (pident >= PIDENT_THRESHOLD and qcovs >= QCOVS_THRESHOLD) else 0
            if flagged:
                n_flagged += 1
            fout.write(f"{gid}\t{pident:.2f}\t{qcovs:.1f}\t{flagged}\n")

    print(f"total_representatives={n_total} flagged_likely_host_or_eve={n_flagged}")


if __name__ == "__main__":
    main()
