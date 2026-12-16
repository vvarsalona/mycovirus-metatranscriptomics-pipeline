# Stage 05b (within-pool dereplication) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does and why it's needed

Trinity assembles transcripts, not genomes — the same underlying virus sequence in one pool often comes out as several near-identical contigs (splice/assembly isoforms, overlapping fragments, slightly different trimmed ends). CLAUDE.md's Stage 05 calls for clustering each pool's candidates at 90% nucleotide identity over 90% length and keeping the longest contig per cluster, specifically to collapse that redundancy before anything downstream (abundance counting, phylogeny) double-counts the same virus as if it were several.

## Inputs

- `results/05_curation/<pool>_candidates.fasta` × 29 (from the merge step, 1,992 candidate contigs total).

## Method (`scripts/real_05b_dereplicate.slurm`)

`mmseqs easy-cluster` per pool, with:
- `--min-seq-id 0.9 -c 0.9 --cov-mode 0` — 90% identity over 90% **mutual** coverage (both query and target must each be ~90% covered by the alignment), matching CLAUDE.md's "90% nt identity over 90% length" spec.
- `--cluster-mode 2` — greedy clustering by sequence length, which makes mmseqs2 pick the **longest** sequence in each cluster as the representative (mmseqs2's default cluster-mode picks representatives by a different greedy-coverage heuristic that doesn't guarantee longest-wins, so this flag was necessary to match the paper's "keep the longest contig per cluster" instruction specifically).

One snag worth recording: the first attempt (8GB RAM request) hit an out-of-memory kill within 15 seconds on mmseqs2's nucleotide-mode prefilter step, even for pools with as few as 13–50 candidate sequences — this looks like mmseqs2's nucleotide clustering mode has a nontrivial fixed memory floor regardless of input size, not something that scales down with a tiny input. Bumping to 32GB fixed it immediately (job completed in 4m05s for all 29 pools). Noted here in case the same jump is needed again for any later mmseqs2 step in this pipeline.

## Outputs

- `results/05_curation/<pool>_derep_rep_seq.fasta` × 29 — representative (longest) sequence per cluster.
- `results/05_curation/<pool>_derep_cluster.tsv` × 29 — representative → member contig adjacency list (needed later: all members of a cluster represent the same underlying sequence, so reads mapping to any member in Stage 06's abundance step should be attributed to the representative).
- `results/05_curation/<pool>_derep_all_seqs.fasta` × 29 — per-cluster FASTA-like grouping (mmseqs2's standard easy-cluster output, kept for reference).

## Results

| Metric | Count |
|---|---|
| Candidate contigs going in (29 pools) | 1,992 |
| Representatives after within-pool dereplication | **1,568** |
| Reduction | ~21% |

This 21% reduction is from Trinity isoform/fragment redundancy *within* a single pool only — it does **not** yet collapse the same virus appearing independently across multiple pools (e.g., a virus present in both BCS7 and BCS9 still counts as two separate representative sequences at this point). That cross-pool collapsing is a later CLAUDE.md Stage 05 sub-step ("group variants [at] >95% aa identity and identical genome organization"), which is why 1,568 is still far above the paper's final count of 158 representatives / 109 complete-CDS sequences / 92 final viruses — the gap is expected at this point in the pipeline, not a discrepancy to resolve yet.

## Why this matters

Dereplication is what keeps every later count honest. Without it, Stage 06's abundance numbers would be split across redundant near-duplicate contigs instead of one real virus, and Stage 07's phylogenies would include near-identical tips that add nothing but visual clutter and inflate apparent diversity.

## What's next

CLAUDE.md's Stage 05 remaining sub-steps are: (1) pick sequences with complete coding sequences (needs ORF prediction — `getorf`/`orfipy`, neither currently installed in the `mycoviro` conda environment, using the mitochondrial genetic code specifically for mitoviruses), and (2) group variants across pools at >95% amino-acid identity with the same genome organization, pairing up multi-segment viruses by conserved termini and co-occurrence. This is a judgment-heavy step (what counts as "identical genome organization," how to define segment pairing) and needs a new tool installed, so I'd like to check in with you before starting it rather than just proceeding.
