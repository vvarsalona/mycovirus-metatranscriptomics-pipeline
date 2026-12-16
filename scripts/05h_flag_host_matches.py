#!/usr/bin/env python3
"""
Stage 05g (part 2): flag virus_group representatives whose best BLASTn hit
against the B. cinerea host genome is high-identity + high-coverage --
these look like host sequence or endogenized viral elements (EVEs) rather
than a free viral genome segment, per CLAUDE.md Stage 04 step 3's note that
"mapping to the B. cinerea genome helps" separate the two.

Thresholds (pident >= 95, qcovs >= 80) are a documented modeling choice,
not a value taken from the paper -- CLAUDE.md doesn't specify exact
numbers for this check.
"""
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
BLAST_TSV = CURATION_DIR / "virus_groups_vs_bcinerea_genome.tsv"
GROUPS_SUMMARY = CURATION_DIR / "virus_groups_summary.tsv"
OUT_SUMMARY = CURATION_DIR / "virus_groups_summary_hostflagged.tsv"

PIDENT_THRESHOLD = 95.0
QCOVS_THRESHOLD = 80.0

COLS = ["qseqid","sseqid","pident","length","mismatch","gapopen","qstart","qend",
        "sstart","send","evalue","bitscore","qlen","slen","qcovs","stitle"]


def main():
    best_hit = {}  # qseqid -> (pident, qcovs, sseqid, stitle)
    if BLAST_TSV.exists():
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
                    best_hit[q] = (pident, qcovs, row["sseqid"], row["stitle"])

    n_flagged = 0
    n_total = 0
    with open(GROUPS_SUMMARY) as fin, open(OUT_SUMMARY, "w") as fout:
        header = next(fin).rstrip("\n")
        fout.write(header + "\tbcinerea_genome_pident\tbcinerea_genome_qcovs\tlikely_host_or_eve\n")
        for line in fin:
            n_total += 1
            fields = line.rstrip("\n").split("\t")
            rep_id = fields[0]
            hit = best_hit.get(rep_id)
            if hit is None:
                fout.write(line.rstrip("\n") + "\tNA\tNA\t0\n")
                continue
            pident, qcovs, _, _ = hit
            flagged = 1 if (pident >= PIDENT_THRESHOLD and qcovs >= QCOVS_THRESHOLD) else 0
            if flagged:
                n_flagged += 1
            fout.write(line.rstrip("\n") + f"\t{pident:.2f}\t{qcovs:.1f}\t{flagged}\n")

    print(f"total_virus_groups={n_total} flagged_likely_host_or_eve={n_flagged} "
          f"remaining_after_filter={n_total - n_flagged}")


if __name__ == "__main__":
    main()
