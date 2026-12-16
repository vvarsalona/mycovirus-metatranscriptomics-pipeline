# Stage 05c (ORF prediction) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does and why

CLAUDE.md's Stage 05 calls for picking sequences with complete coding sequences and predicting ORFs (using the mitochondrial genetic code for mitoviruses specifically). This step combines all 29 pools' within-pool-dereplicated representatives (1,568 sequences) into one working set, predicts the best open reading frame for each under two genetic codes, and flags which ones look like complete CDSs — setting up the next sub-step (cross-pool grouping of the same virus found in multiple pools).

## A debugging note worth recording (deviation-adjacent, but a tooling gotcha rather than a scientific one)

The first attempt combined pools and contig IDs into headers like `BCS9|TRINITY_DN9685_c0_g1_i1` (pool, pipe, original contig ID) for global uniqueness across pools. This caused `getorf` to hang indefinitely — even a 5-sequence, <10kb test file timed out after 30 seconds with near-zero actual CPU time, meaning it was stuck, not slow. Root cause, confirmed by a controlled test: **EMBOSS's sequence-ID parser treats `|`-delimited IDs specially** (it's built to recognize NCBI-style `gi|12345|ref|NC_001802.1|` identifiers), and an ID shaped like `BCS9|TRINITY_...` that doesn't match that expected shape sends it into a pathological path. Switching the separator to `__` (double underscore — e.g. `BCS9__TRINITY_DN9685_c0_g1_i1`) fixed it immediately; the real job then finished in 6 seconds. Worth remembering for any later step that builds sequence IDs for EMBOSS tools (or honestly, any bioinformatics tool) — avoid `|` in generated sequence identifiers.

## Inputs

- `results/05_curation/<pool>_derep_rep_seq.fasta` × 29 (the within-pool-dereplicated representatives from Stage 05b).

## Method (`scripts/05c_combine_reps.py`, `scripts/real_05c_orf_predict.slurm`, `scripts/05d_parse_orfs.py`)

1. Combine all 29 pools' representatives into `results/05_curation/all_representatives.fasta` (1,568 sequences) with globally-unique `<pool>__<contig_id>` headers, plus a metadata table recording each sequence's pool/original-ID/length.
2. Run `getorf -find 1` (translation of START-to-STOP ORFs, both strands) twice: once under the standard genetic code (table 0) and once under the mold/protozoan/coelenterate mitochondrial code (table 4 — the code CLAUDE.md specifies for mitoviruses).
3. For each representative, keep the single longest ORF found across both genetic codes/both strands, recording which genetic code produced it.
4. Flag a representative as having a "complete CDS" if that longest ORF's nucleotide span covers ≥90% of the contig's own length — a documented modeling choice (CLAUDE.md doesn't give an exact numeric threshold), meant to capture "the ORF runs end-to-end with little leftover UTR," not an exact value from the paper.

## Outputs

- `results/05_curation/all_representatives.fasta` / `_meta.tsv` — the combined working set.
- `results/05_curation/orf_table0.fasta`, `orf_table4.fasta` — raw getorf output under each genetic code.
- `results/05_curation/orf_summary.tsv` — one row per representative: pool, contig ID, length, which genetic code/strand/coordinates gave the best ORF, ORF length (nt and aa), coverage fraction, complete-CDS flag.
- `results/05_curation/orf_best.fasta` — the translated protein sequence of each representative's best ORF (this is what the next step, cross-pool clustering, will operate on).

## Results

| Metric | Count |
|---|---|
| Representatives processed | 1,568 |
| Got at least one ORF (either genetic code) | 1,568 (100%) |
| Flagged complete CDS (ORF covers ≥90% of contig length) | **686** |

686 complete-CDS representatives, still pre-cross-pool-deduplication, sits in a reasonable position relative to the paper's eventual 109 complete-CDS sequences — the gap is expected here too, for the same reason as the last step: the same virus found in multiple pools is still counted once per pool at this point.

## Why this matters

A "contig" isn't the same thing as "a virus" until it's shown to actually encode a protein the way a real functional viral genome segment would — a complete, in-frame CDS is much stronger evidence of a genuine (not spurious/partial/assembly-artifact) viral sequence than a BLAST hit alone, and it's also required for the later phylogeny stage (which works from RdRp protein sequences, not raw nucleotide contigs).

## Next

Cross-pool clustering: group the `orf_best.fasta` protein sequences at >95% amino-acid identity (CLAUDE.md's threshold) to collapse the same virus/segment found in different pools into single entries — this is the step that should bring the count down from 1,568/686 toward something closer to the paper's final 158/109/92 figures.
