# Stage 05e (cross-pool protein clustering) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does and why

Every prior Stage 05 sub-step (merge, within-pool dereplication, ORF prediction) still kept the same virus as a *separate* entry for every pool it happened to show up in. CLAUDE.md's Stage 05 explicitly calls for collapsing that: "group variants (>95% aa identity and identical genome organization)" across the whole dataset. This is the step that actually does that collapse, and it's the first point in the pipeline where a single row can represent "this virus, found in however many pools" rather than "this contig, from one pool."

## Inputs

- `results/05_curation/orf_best.fasta` — the best-ORF protein translation for each of the 1,568 within-pool representatives (from Stage 05c).
- `results/05_curation/orf_summary.tsv` — per-representative metadata (pool, complete-CDS flag, etc.), used afterward to annotate each group.

## Method (`scripts/real_05e_crosspool_cluster.slurm`, `scripts/05f_summarize_virus_groups.py`)

`mmseqs easy-cluster` on the protein sequences, pooling all 29 pools together: `--min-seq-id 0.95 -c 0.8 --cov-mode 0 --cluster-mode 2` — 95% amino-acid identity (CLAUDE.md's threshold), 80% mutual coverage (looser than the 90% used for nt dereplication, since a partial-CDS representative from one pool and a complete-CDS representative of the same virus from another pool won't always align end-to-end), and `--cluster-mode 2` again to make the longest/most-complete member the group's representative.

## Outputs

- `results/05_curation/virus_groups_rep_seq.fasta` — one representative protein sequence per virus group.
- `results/05_curation/virus_groups_cluster.tsv` — representative → member adjacency list (which pool/contig each group's members came from).
- `results/05_curation/virus_groups_summary.tsv` — one row per virus group: member count, how many distinct pools it spans, which pools, the representative's pool/contig/ORF length, whether any member is complete-CDS, and a Spain/Italy/shared geography tag.

## Results

| Metric | Count |
|---|---|
| Representatives going in | 1,568 |
| **Virus groups after cross-pool clustering** | **725** |
| Groups spanning more than one pool | 221 |
| Groups with at least one complete-CDS member | 429 |
| Geography: found in both Spain and Italy pools ("shared") | 94 |
| Geography: Spain-pools only | 449 |
| Geography: Italy-pools only | 182 |

## How this compares to the paper (context, not a target to hit exactly)

| Stage | Paper | This pipeline (so far) |
|---|---|---|
| Raw candidate contigs >1000bp | 1,269 | 1,992 (Stage 05a) |
| After dereplication (90% id/len) | 158 | 1,568 within-pool → **725** after also collapsing across pools |
| With complete CDS | 109 | 429 |
| Final named viruses | 92 | *(not yet — see below)* |
| Geographic split | 55 shared / 32 Spain-only / 5 Italy-only | 94 shared / 449 Spain-only / 182 Italy-only |

**725 and 429 are still meaningfully higher than the paper's 158/109**, and the geography split shows a much larger Spain-only group than the paper's. A few things likely explain part of the gap (not a claim that all of it is explained — this needs your judgment, which is exactly why I'm stopping here rather than declaring Stage 05 finished):

1. **No host-sequence/EVE filtering has happened yet.** CLAUDE.md Stage 04 step 3 and Stage 05 both anticipate removing endogenized viral elements and pure host sequence that happened to score a hit — I haven't yet checked candidates against the *B. cinerea* genome (`data/ref/bcinerea_genome/`, already downloaded) the way the paper's own pipeline does. The 148 "ambiguous" candidates flagged back in Stage 05a (best nr hit is non-viral, viral signal only secondary) are the most likely place this inflation is hiding.
2. **The 95%-identity/80%-coverage clustering is deliberately permissive** compared to doing a stricter identity-and-genome-organization check by hand (which the paper's own curation did manually, per CLAUDE.md's notes on Table 2/3) — some of the 725 groups may be fragments of the same virus that a human curator would merge but a single identity threshold doesn't.
3. **Database/tool drift** (different nr snapshot, different clustering tool than the paper used) is expected to shift exact numbers somewhat — CLAUDE.md flags this as expected drift, not an error to chase down to zero.

## What's NOT done yet in Stage 05

- **Host-sequence/EVE filtering** against the *B. cinerea* genome (not started).
- **Multi-segment virus pairing** — grouping together *different* virus_groups that are actually separate segments of the same multi-segment virus (e.g., the paper's bisegmented BcBNV1/2/3/5, trisegmented BcBV1, tetrasegmented BcMyV4). This can't be done by sequence clustering (different segments have no sequence homology to each other) — it needs co-occurrence-across-pools analysis plus comparing conserved 5′/3′ termini, which CLAUDE.md itself flags as the harder, more exploratory part of this stage.
- Final `results/05_curated_viruses.tsv` / `.fasta` deliverables (CLAUDE.md's named Stage 05 output format) haven't been assembled yet — `virus_groups_summary.tsv` is the raw material for it, not the final product.

Given how much judgment is involved in all three of those (what counts as a false positive worth excluding, what counts as "identical genome organization," how aggressively to pair segments), I'd like your input on how to proceed rather than making those calls unilaterally.
