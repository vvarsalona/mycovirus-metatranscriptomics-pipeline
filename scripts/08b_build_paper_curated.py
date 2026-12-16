#!/usr/bin/env python3
"""
Stage 08b: build paper_curated_109.fasta -- the paper's own deposited
GenBank sequences (ground-truth set), one record per genome segment,
headers reformatted to virusID|segment|pool.

data/ref/paper_viruses.fasta (downloaded for Stage 04's BLASTn screen)
has 129 headers, but only 103 are byte-distinct sequences -- the other 26
are RefSeq (NC_...) / original-submission (MN.../MT...) accession pairs
for the literal same deposited sequence. Deduplicated by exact sequence
content (keeping the non-RefSeq accession when both exist, since that is
the paper's own originally-submitted accession) to get one record per
truly distinct deposited sequence -- 103, close to the paper's stated 109
(see docs/deviations.md for the gap).
"""
import hashlib
import re
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
IN_FASTA = ROOT / "data" / "ref" / "paper_viruses.fasta"
OUT_DIR = ROOT / "results" / "08_vhamster"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SEGMENT_RE = re.compile(r"\bsegment\s+([A-Za-z0-9]+)\b", re.IGNORECASE)
POOL_RE = re.compile(r"isolate\s+(BC[SI]\d+)", re.IGNORECASE)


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
    records = list(read_fasta(IN_FASTA))

    by_seq_hash = {}
    for header, seq in records:
        h = hashlib.md5(seq.upper().encode()).hexdigest()
        by_seq_hash.setdefault(h, []).append((header, seq))

    out_fasta = OUT_DIR / "paper_curated_109.fasta"
    out_meta = OUT_DIR / "paper_curated_109_meta.tsv"
    n = 0
    n_dedup_dropped = 0
    import csv
    with open(out_fasta, "w") as ffa, open(out_meta, "w", newline="") as fmeta:
        w = csv.writer(fmeta, delimiter="\t")
        w.writerow(["header", "accession", "virus_name", "segment", "pool", "dropped_duplicate_accessions"])
        for h, group in by_seq_hash.items():
            # prefer the non-RefSeq accession as primary
            group.sort(key=lambda hs: hs[0].startswith("NC_"))
            primary_header, seq = group[0]
            dropped = [g[0].split()[0] for g in group[1:]]
            n_dedup_dropped += len(dropped)

            accession = primary_header.split()[0]
            rest = primary_header[len(accession):].strip()
            seg_match = SEGMENT_RE.search(rest)
            segment = seg_match.group(1) if seg_match else "U"
            pool_match = POOL_RE.search(rest)
            pool = pool_match.group(1) if pool_match else "unknown"
            virus_name = rest.split(" isolate")[0].strip()

            out_header = f"{accession}|{segment}|{pool}"
            ffa.write(f">{out_header}\n")
            for i in range(0, len(seq), 70):
                ffa.write(seq[i:i+70] + "\n")
            w.writerow([out_header, accession, virus_name, segment, pool, ";".join(dropped)])
            n += 1

    print(f"wrote {n} sequences to {out_fasta} ({n_dedup_dropped} duplicate accessions dropped "
          f"from {len(records)} input headers)")


if __name__ == "__main__":
    main()
