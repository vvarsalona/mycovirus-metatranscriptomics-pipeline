# Stage 04 (DIAMOND blastx vs nr) — Benchmark Report

**Date:** 2026-11-30
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this benchmark was for

Before committing a 29-pool array job against the 349GB/707M-sequence nr database, I tested on one pool (**BCS17**, the smallest at 17,930 contigs > 1,000 nt) to get real timing/memory numbers instead of guessing — same approach used earlier in this project for the Trinity assembly step.

## Inputs

- `work/blastdb_filtered/BCS17_contigs_gt1000.fasta` (17,930 contigs, from the earlier BLASTn stage).
- `data/ref/nr_db/nr.dmnd` (707M sequences, 273B letters, built in the prior step).

## What was tested

Two DIAMOND `blastx` sensitivity settings, same query/db/evalue(1e-5)/max-target-seqs(5), 16 CPUs, 64 GB RAM cap, timed with `/usr/bin/time -v`:

| Mode | Result |
|---|---|
| **default (fast)** | ✅ Completed: **1h35m22s** wall clock, **14.7 GB** peak RAM. 87,689 hit lines, 17,731 of 17,930 contigs (98.9%) got at least one nr hit. |
| **`--sensitive`** | ❌ Did not finish — at the rate observed (7 of 137 reference blocks in 28 min), it projected to roughly **9 hours** for this one pool, far beyond the benchmark job's 4h cap. You chose to let it time out rather than spend another several hours confirming the exact number, since the ~6x cost-per-pool difference vs. default mode was already clear enough to decide on. |

## Why the 98.9%-hit number isn't the useful signal here

Almost every contig matching *something* in nr is expected and not informative by itself — nr contains huge numbers of fungal (including *Botrytis*-relative) protein sequences, so most host transcripts will hit something. The value of this screen isn't "hit or no hit," it's the **taxonomy columns** (`staxids`, `sscinames`, `sskingdoms`) attached to each hit, which Stage 04 step 3 (CLAUDE.md) uses to separate real viral contigs (hits whose taxonomy sits in known virus lineages, often also at high identity to a non-*Botrytis* organism) from host sequence (hits landing squarely in Fungi/*Botrytis*). That filtering happens in the next sub-stage, not in this one.

## Decision: use default/fast mode for the real run

Given `--sensitive` costs roughly 6x more time per pool for what would likely be a modest recall gain on a handful of divergent sequences, and the cluster's current resource contention already made simple resource sizing matter (see the makedb queue story), **default/fast mode is what the real 29-pool array will use.** This is a recorded deviation from doing an exhaustive sensitivity sweep, not from the paper (the paper didn't use DIAMOND at all — it used NCBI BLAST 2.8 against nr in 2019). If specific candidate viral contigs turn out to need a second look later (e.g., to resolve a borderline or missing hit), re-running just those few contigs with `--sensitive` or `--ultra-sensitive` is cheap and can happen during Stage 05 curation rather than across all 684,748 contigs now.

## Proposed real-run resources (for the 29-task array)

Based on the confirmed default-mode run (1h35m22s / 14.7 GB for the smallest pool, 17,930 contigs) and the largest pool being BCS2 at 29,111 contigs (~1.6x more query sequences, though most of the 1h35m is fixed-cost database scanning across nr's 137 reference blocks rather than query-count-scaling time, so the largest pool shouldn't scale a full 1.6x):

```
#SBATCH --qos=owl_normal_short   # same lesson as the makedb step: short QOS queues much faster
#SBATCH --time=04:00:00          # ~2.5x margin over the confirmed smallest-pool time
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G                # ~2x margin over the observed 14.7GB peak
#SBATCH --array=1-29
```

This mirrors the already-completed BLASTn-vs-paper-viruses array job's structure (`real_04_viral_id.slurm`), reusing the same `config/pools.tsv` lookup and the same `work/blastdb_filtered/<pool>_contigs_gt1000.fasta` inputs. Output goes to `results/04_viral_id_nr/<pool>_vs_nr.tsv` with the same tab-separated format as the BLASTn screen plus three extra taxonomy columns (`staxids`, `sscinames`, `sskingdoms`).
