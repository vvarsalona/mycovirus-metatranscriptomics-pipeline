# Stage 06 (abundance and presence/absence) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does

Per CLAUDE.md Section 6: map each pool's cleaned reads back to the curated virus set (bwa mem; samtools), count mapped reads per virus per pool, apply the paper's >500-read presence threshold, and reproduce the Fig 1/Fig 2-style bubble charts and the geographic summary (paper: 55 shared / 32 Spain-only / 5 Italy-only).

This is also the first point in the pipeline where Stage 05's curated calls get tested against independent evidence (raw read depth) rather than assembly/BLAST signal alone — a contig can look like a clean, complete-CDS "virus" in Stage 05 and still turn out to be unsupported by actual sequencing depth once reads are mapped back.

## Method

1. **`06a_bwa_index`** — bwa-indexed `results/05_curated_viruses.fasta` (106 representative sequences, one per virus_id+segment).
2. **`06b_bwa_map`** (29-task Slurm array, job 1621303) — for each pool, `bwa mem` the pool's cleaned paired reads (`data/clean/<pool>/<run>_clean_{1,2}.fastq.gz`, i.e. post-adapter/rRNA-removal reads from Stage 02) against the curated set, sorted with samtools, then filtered to primary-mapped-only alignments (`samtools view -F 0x904`, dropping unmapped/secondary/supplementary) before `samtools idxstats`. All 29 tasks completed with zero failures; single-pool test run took ~7 min wall-clock, full array (15-way concurrency) finished in well under an hour.
3. **`06c_aggregate_abundance.py`** — joined all 29 pools' idxstats into a reference × pool and a virus_id × pool (segments summed) read-count matrix, applied the `>500` presence threshold, and called each virus's geography (shared / Spain-only / Italy-only / absent in all pools at threshold) by checking which regions (`config/pools.tsv`) have it present.
4. **`06d_plot_bubbles.py`** — Fig 1 (Spain pools) / Fig 2 (Italy pools) style bubble charts: virus × pool grid, dot size/color scaled to log10(mapped reads), ordered shared-viruses-first.

## Outputs (`results/06_abundance/`)

- `read_counts_per_reference.tsv` — raw mapped-read counts, one row per curated-set sequence (106), one column per pool (29).
- `read_counts_per_virus.tsv` — same, summed across a virus's segments (91 virus_ids).
- `presence_absence.tsv` — binary >500-read call per virus per pool, plus `n_pools_present` and `geography_observed`.
- `geography_summary.tsv` — observed vs. paper's shared/Spain-only/Italy-only counts.
- `fig1_spain_bubble.png` (79 viruses × 17 Spain pools), `fig2_italy_bubble.png` (56 viruses × 12 Italy pools).

## Results vs. paper (Section 5)

| Category | Observed | Paper |
|---|---|---|
| Shared (both countries) | 51 | 55 |
| Spain-only | 28 | 32 |
| Italy-only | 5 | **5 (exact match)** |
| Absent in all pools at >500-read threshold | 7 | 0 (implicitly) |
| Total virus_ids tested | 91 | 92 |

51+28+5 = 84 of 91 virus_ids are detected (>500 reads) in at least one pool; the other 7 are not detected anywhere at that threshold (see below).

## Validation: multi-segment co-occurrence

As an independent sanity check (beyond Stage 05's own segment-pairing logic), I checked whether a multi-segment virus's segments actually travel together in the read data, which is exactly what should happen biologically since segments of the same virus particle are co-replicated. For **Botrytis cinerea mycovirus 4** (the tetrasegmented CLAUDE.md test case), all four segments (RNA1–RNA4) are present (>500 reads) in **exactly the same 7 pools** (BCS4/7/12/13/14/15/16), with comparable within-pool orders of magnitude (e.g. BCS16: RNA1=4,989, RNA2=7,049, RNA3=27,260, RNA4=11,181 reads). This is strong independent confirmation that Stage 05's segment-pairing fix produced biologically coherent groupings, not an artifact of the grouping heuristic.

The most abundant viruses overall are *Botrytis cinerea* mitoviruses (mitovirus 9 reaching 14.8M mapped reads in its top pool), which matches the paper's own characterization of mitoviruses as very high-copy-number/high-titer mycoviruses — another sanity check that passed.

## Flag for your attention: 7 curated "viruses" undetected in every pool

These 91 virus_ids all passed Stage 05's curation (BLASTn/DIAMOND hit, dereplication, ORF completeness), but **none of their 29 pools reach the paper's own >500-mapped-read presence threshold** when cleaned reads are mapped back:

| virus_id | virus_name | max reads, any pool |
|---|---|---|
| VG0073 | Colletotrichum gloeosporioides polymycovirus virus 1 | <500 |
| VG0074 | Cucumber mosaic virus (strain Trk7) | <500 |
| VG0077 | Lichen partiti-like RNA virus sp. | <500 |
| VG0082 | Rice dwarf-associated bunya-like virus | <500 |
| VG0083 | Sclerotinia sclerotiorum RNA virus L-WX | <500 |
| VG0087 | Sclerotinia sclerotiorum mycoalphavirus virus 1 | <500 |
| VG0091 | finch CRESS-DNA virus | <500 |

All seven are **nr-anchored candidates** (not in the paper's own 92/109-virus reference set — see `docs/STAGE05_regroup_fix_2026-12-01.md`), and three of them (Cucumber mosaic virus, Sclerotinia sclerotiorum mycoalphavirus virus 1, finch CRESS-DNA virus) are exactly the ones already flagged as suspicious-looking in `STAGE05k_segment_pairing_2026-12-01.md` on name grounds alone (odd host/geographic associations for a pure-culture *Botrytis* dataset). The read-mapping result here is independent evidence pointing the same way for all seven: whatever assembled these contigs (low-coverage misassembly, cross-contamination, or a genuinely rare variant too divergent from the representative sequence to map), they don't have supporting sequencing depth under the paper's own detection criterion.

I have **not removed them** from the curated set — per your standing instruction not to tighten filters to chase the paper's numbers, I'm treating this as a flag for your review rather than an automatic exclusion. `presence_absence.tsv` records them as `absent_all_pools` so downstream stages (09's master table) can treat them as "curated but unconfirmed by abundance" rather than silently dropping them.

## Where this leaves Stage 06

| Sub-step | Status |
|---|---|
| bwa index of curated set | done |
| Map all 29 pools' cleaned reads | done, 0 failures |
| Reference/virus × pool read-count matrices | done |
| >500-read presence/absence + geography call | done (51/28/5, vs paper 55/32/5) |
| Fig 1/2-style bubble charts | done |

Next CLAUDE.md stage: 07 (taxonomy and phylogeny — RdRp extraction, alignment, IQ-TREE), not started.
