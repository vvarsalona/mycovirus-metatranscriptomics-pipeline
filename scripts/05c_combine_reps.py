#!/usr/bin/env python3
"""
Stage 05c: combine all 29 pools' within-pool-dereplicated representatives
into one FASTA with globally-unique headers ("<pool>__<contig_id>"), since
Trinity contig IDs are only unique within a pool and the next steps
(ORF prediction, cross-pool clustering) need to operate across all pools
at once.

Separator note: a "|" separator (e.g. "BCS9|TRINITY_...") was tried first
and triggers a severe EMBOSS getorf slowdown/hang -- EMBOSS's sequence-ID
parser treats "|"-delimited IDs specially (NCBI "gi|.../ref|..." style
parsing) and falls into a pathological path for IDs that don't match that
shape. "__" avoids it entirely and was confirmed fast in testing.
"""
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
POOLS_TSV = ROOT / "config" / "pools.tsv"
CURATION_DIR = ROOT / "results" / "05_curation"
OUT_FASTA = CURATION_DIR / "all_representatives.fasta"
OUT_META = CURATION_DIR / "all_representatives_meta.tsv"


def main():
    with open(POOLS_TSV) as fh:
        next(fh)
        pools = [line.rstrip("\n").split("\t")[3] for line in fh]

    n_total = 0
    with open(OUT_FASTA, "w") as fout, open(OUT_META, "w") as fmeta:
        fmeta.write("global_id\tpool\tcontig_id\tlength\n")
        for pool in pools:
            rep_fasta = CURATION_DIR / f"{pool}_derep_rep_seq.fasta"
            if not rep_fasta.exists():
                print(f"pool={pool} SKIP (no derep output)")
                continue
            n_pool = 0
            seq_len = 0
            contig_id = None
            seq_chunks = []

            def flush():
                nonlocal n_pool, n_total
                if contig_id is None:
                    return
                global_id = f"{pool}__{contig_id}"
                seq = "".join(seq_chunks)
                fout.write(f">{global_id}\n{seq}\n")
                fmeta.write(f"{global_id}\t{pool}\t{contig_id}\t{len(seq)}\n")
                n_pool += 1
                n_total += 1

            with open(rep_fasta) as fin:
                for line in fin:
                    line = line.rstrip("\n")
                    if line.startswith(">"):
                        flush()
                        contig_id = line[1:].split()[0]
                        seq_chunks = []
                    else:
                        seq_chunks.append(line)
                flush()
            print(f"pool={pool} representatives={n_pool}")

    print(f"TOTAL representatives combined = {n_total}")


if __name__ == "__main__":
    main()
