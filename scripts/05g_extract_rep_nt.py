#!/usr/bin/env python3
"""
Stage 05g (part 1): pull the nucleotide sequence of each virus_group's
chosen representative (currently only have the protein ORF translation
for representatives) out of all_representatives.fasta, for BLASTn
screening against the B. cinerea host genome.
"""
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
ALL_REPS_FASTA = CURATION_DIR / "all_representatives.fasta"
GROUP_REP_PROTEIN_FASTA = CURATION_DIR / "virus_groups_rep_seq.fasta"
OUT_FASTA = CURATION_DIR / "virus_groups_rep_nt.fasta"


def read_fasta_ids(path):
    ids = []
    with open(path) as fh:
        for line in fh:
            if line.startswith(">"):
                ids.append(line[1:].strip().split()[0])
    return ids


def main():
    wanted = set(read_fasta_ids(GROUP_REP_PROTEIN_FASTA))

    n_written = 0
    with open(ALL_REPS_FASTA) as fin, open(OUT_FASTA, "w") as fout:
        write_this = False
        for line in fin:
            if line.startswith(">"):
                name = line[1:].strip().split()[0]
                write_this = name in wanted
                if write_this:
                    n_written += 1
            if write_this:
                fout.write(line)

    print(f"wanted={len(wanted)} written={n_written}")


if __name__ == "__main__":
    main()
