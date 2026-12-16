#!/usr/bin/env python3
"""
Stage 05d: parse getorf output (run under both the standard genetic code,
table 0, and the mold/protozoan/coelenterate-mitochondrial code, table 4 --
the code CLAUDE.md specifies for mitoviruses) and, for each representative
contig, pick the single longest START-to-STOP ORF across both tables.

"Complete CDS" is operationalized as: the longest ORF's nucleotide span
covers >= 90% of the contig's own length (i.e. the ORF runs from close to
one end of the assembled contig to close to the other, leaving little
UTR/flanking sequence unaccounted for) -- this is a documented modeling
choice (CLAUDE.md doesn't give an exact numeric threshold for "complete"),
not a value taken from the paper.
"""
import re
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
META_TSV = CURATION_DIR / "all_representatives_meta.tsv"
ORF_T0 = CURATION_DIR / "orf_table0.fasta"
ORF_T4 = CURATION_DIR / "orf_table4.fasta"
OUT_TSV = CURATION_DIR / "orf_summary.tsv"
OUT_FASTA = CURATION_DIR / "orf_best.fasta"

HEADER_RE = re.compile(r"^>(?P<seqid>.+)_(?P<n>\d+) \[(?P<a>\d+) - (?P<b>\d+)\]")


def parse_orf_fasta(path, table):
    """Yield (seqid, start, end, nt_len, strand, protein_seq) for every ORF."""
    seqid = None
    start = end = None
    chunks = []

    def flush():
        if seqid is None:
            return None
        protein = "".join(chunks)
        a, b = int(start), int(end)
        if a <= b:
            strand = "+"
            nt_len = (b - a + 1)
        else:
            strand = "-"
            nt_len = (a - b + 1)
        return (seqid, min(a, b), max(a, b), nt_len, strand, protein, table)

    with open(path) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith(">"):
                rec = flush()
                if rec:
                    yield rec
                m = HEADER_RE.match(line)
                if not m:
                    seqid = None
                    continue
                seqid = m.group("seqid")
                start = m.group("a")
                end = m.group("b")
                chunks = []
            else:
                chunks.append(line)
        rec = flush()
        if rec:
            yield rec


def main():
    lengths = {}
    with open(META_TSV) as fh:
        next(fh)
        for line in fh:
            gid, pool, contig_id, length = line.rstrip("\n").split("\t")
            lengths[gid] = int(length)

    best = {}  # seqid -> orf record (longest nt_len seen so far)
    for path, table in [(ORF_T0, 0), (ORF_T4, 4)]:
        if not path.exists():
            continue
        for rec in parse_orf_fasta(path, table):
            seqid = rec[0]
            if seqid not in best or rec[3] > best[seqid][3]:
                best[seqid] = rec

    with open(OUT_TSV, "w") as ftsv, open(OUT_FASTA, "w") as ffasta:
        ftsv.write("global_id\tpool\tcontig_id\tcontig_len\torf_table\tstrand\t"
                    "orf_start\torf_end\torf_nt_len\torf_aa_len\tcoverage_frac\tcomplete_cds\n")
        for gid, contig_len in lengths.items():
            pool, contig_id = gid.split("__", 1)
            rec = best.get(gid)
            if rec is None:
                ftsv.write(f"{gid}\t{pool}\t{contig_id}\t{contig_len}\tNA\tNA\tNA\tNA\t0\t0\t0.0\t0\n")
                continue
            _, a, b, nt_len, strand, protein, table = rec
            cov = nt_len / contig_len if contig_len else 0.0
            complete = 1 if cov >= 0.9 else 0
            aa_len = len(protein.rstrip("*"))
            ftsv.write(f"{gid}\t{pool}\t{contig_id}\t{contig_len}\t{table}\t{strand}\t"
                       f"{a}\t{b}\t{nt_len}\t{aa_len}\t{cov:.4f}\t{complete}\n")
            ffasta.write(f">{gid}\n{protein}\n")

    n_total = len(lengths)
    n_with_orf = sum(1 for gid in lengths if gid in best)
    n_complete = 0
    with open(OUT_TSV) as fh:
        next(fh)
        for line in fh:
            if line.rstrip("\n").split("\t")[-1] == "1":
                n_complete += 1
    print(f"total_representatives={n_total} with_orf={n_with_orf} complete_cds={n_complete}")


if __name__ == "__main__":
    main()
