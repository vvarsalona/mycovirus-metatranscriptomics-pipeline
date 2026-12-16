#!/usr/bin/env python3
"""
Stage 08a: build my_curated.fasta -- our own Stage05 curated contigs,
one record per genome segment, headers reformatted to virusID|segment|pool
per CLAUDE.md Section 7's VHAMSTeR input spec.
"""
import csv
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATED_TSV = ROOT / "results" / "05_curated_viruses.tsv"
CURATED_FASTA = ROOT / "results" / "05_curated_viruses.fasta"
OUT_DIR = ROOT / "results" / "08_vhamster"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_fasta(path):
    header, chunks = None, []
    with open(path) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith(">"):
                if header is not None:
                    yield header, "".join(chunks)
                header, chunks = line[1:], []
            else:
                chunks.append(line)
        if header is not None:
            yield header, "".join(chunks)


def main():
    seqs = dict(read_fasta(CURATED_FASTA))

    out_fasta = OUT_DIR / "my_curated.fasta"
    out_meta = OUT_DIR / "my_curated_meta.tsv"
    n = 0
    with open(CURATED_TSV) as fh, open(out_fasta, "w") as ffa, open(out_meta, "w", newline="") as fmeta:
        r = csv.DictReader(fh, delimiter="\t")
        w = csv.writer(fmeta, delimiter="\t")
        w.writerow(["header", "virus_id", "virus_name", "segment", "pool", "genome_type", "rep_global_id"])
        for row in r:
            gid = row["rep_global_id"]
            seq = seqs.get(gid)
            if not seq:
                print(f"WARNING: no sequence for {gid}")
                continue
            header = f"{row['virus_id']}|{row['segment']}|{row['rep_pool']}"
            ffa.write(f">{header}\n")
            for i in range(0, len(seq), 70):
                ffa.write(seq[i:i+70] + "\n")
            w.writerow([header, row["virus_id"], row["virus_name"], row["segment"],
                        row["rep_pool"], row["genome_type"], gid])
            n += 1
    print(f"wrote {n} sequences to {out_fasta}")


if __name__ == "__main__":
    main()
