# Stage 04 (DIAMOND blastx vs nr) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`
**Cluster:** VT ARC `owl` partition, `ssh owl-login`

Companion to `STAGE04_blastx_benchmark_2026-11-30.md` (the benchmark that set resource sizing) — this covers the real 29-pool run and its results. With this, **Stage 04 is now fully complete** (both the earlier BLASTn-vs-paper-viruses screen and this nr screen).

## What was completed

Job **1614176** (29-task array, `real_04e_diamond_blastx.slurm`), default/fast DIAMOND sensitivity, ran all 29 pools against the nr database built in the previous step. **All 29 tasks COMPLETED, 0 failures.** Total wall time from submission to last finish was under 2 hours (started 21:23, finished before 00:09) — the array ran many pools concurrently, so this was nowhere near 29× the per-pool benchmark time.

## Inputs

- `work/blastdb_filtered/<pool>_contigs_gt1000.fasta` × 29 — the same contig>1000nt filtered sets Stage 04's BLASTn screen already produced (684,748 contigs total across all pools).
- `data/ref/nr_db/nr.dmnd` — the 707M-sequence/273B-letter DIAMOND database built in the prior step.

## Outputs

- `results/04_viral_id_nr/<pool>_vs_nr.tsv` × 29 — per-contig hit table, same core fields as the BLASTn screen (`qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen`) **plus three taxonomy columns**: `staxids`, `sscinames`, `sskingdoms`.
- `docs/run_manifest.tsv` — one row per pool (tool version, query/hit counts).

## Results

| Metric | Total across 29 pools |
|---|---|
| Query contigs (>1,000 nt) | 684,748 |
| Hit lines (evalue < 1e-5, max 5 targets/query) | 3,318,124 |
| Unique contigs with ≥1 nr hit | 674,708 (**98.5%**) |

## Why the 98.5% hit rate is expected, not a finding

This is the single most important thing to understand about this table before using it: **nr contains enormous numbers of fungal (and *Botrytis*-relative) protein sequences**, so nearly every host transcript in a Trinity assembly will match *something* in nr. A 98.5% hit rate says almost nothing about how many of these contigs are viral — it mainly confirms the database and search ran correctly. This matches the per-pool rate already seen in the benchmark (BCS17: 98.9%) and is consistent across every pool (range ~94.7%–99.2%), so there's no pool-specific anomaly here (unlike the earlier BLASTn-vs-paper-viruses screen, where BCS14/15/16/17 stood out — this nr screen doesn't show pools standing out the same way, because it isn't virus-specific to begin with).

**What actually narrows this down to candidate viruses** is the `staxids`/`sscinames`/`sskingdoms` columns this screen adds but the BLASTn screen didn't have: Stage 05 curation (next stage, not started) will use those to separate contigs whose best nr hits sit in known viral taxonomy (or are divergent/non-fungal) from the vast majority that cleanly map to Fungi/*Botrytis* host sequence — combined with the BLASTn-vs-paper-viruses screen's more direct signal (contigs that hit a known mycovirus specifically) and, per CLAUDE.md Stage 04 step 3, mapping to the *B. cinerea* genome (already downloaded, in `data/ref/bcinerea_genome/`) to flag likely host/EVE sequence.

## Why this matters to the pipeline

Stage 04 is the gate between "tens of thousands of assembled contigs per pool" and "a manageable candidate list for curation." With both screens now done:
- BLASTn-vs-paper-viruses: 1,818 raw contig hits against the paper's own 92/109 known mycoviruses (direct evidence of "this looks like a virus we already know").
- DIAMOND-vs-nr: 674,708 contigs with taxonomy-annotated hits (broad context for every contig, including ones that wouldn't match the paper's narrow reference set — this is what can surface genuinely novel viruses absent from 2021's references).

Stage 05 (dereplication and curation, not yet started) is where these two tables actually get combined, filtered, and turned into the curated virus list the rest of the pipeline (abundance mapping, phylogeny, VHAMSTeR) depends on.

## A note on this step's cost, for the record

This single Stage 04 nr screen (database download + build + benchmark + real run) was the most compute-intensive single pipeline step so far: ~227GB downloaded, a ~349GB database built, and roughly 5-6 hours of cluster time across the makedb and blastx jobs combined (not counting the ~4h benchmark job that was allowed to time out deliberately). Worth keeping in mind if similarly broad reference-database screens come up later in the project (e.g., anything else that wants to search all of nr or a comparably large resource).
