# Stage 04 (BLASTn viral screen) — Completion Report

**Date:** 2026-11-30
**Project:** Botrytis cinerea mycovirome re-analysis + VHAMSTeR host prediction
**Cluster:** VT ARC, `owl` partition (connect via `ssh owl-login`)
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## Where this fits in the pipeline

CLAUDE.md (Section 6) lays out 9 stages plus a VHAMSTeR host-prediction stage:

| Stage | Status |
|---|---|
| 00 — setup (envs, dirs, Slurm account) | ✅ done |
| 01 — download 29 SRA runs | ✅ done (job 1560625 family; all 29 pools) |
| 02 — BBTools cleaning (adapters/PhiX/rRNA) | ✅ done |
| 03 — Trinity de novo assembly, per pool | ✅ done (job 1562417; all 29 pools, incl. BCS16 re-run) |
| **04 — viral contig identification** | 🟡 **BLASTn half done (this report); DIAMOND/nr half not started — needs a decision, see below** |
| 05 — dereplication + curation | ⬜ not started |
| 06 — abundance / presence-absence (bwa mapping) | ⬜ not started |
| 07 — taxonomy + phylogeny (IQ-TREE) | ⬜ not started |
| 08 — VHAMSTeR host prediction | ⬜ not started |
| 09 — integration, figures, final report | ⬜ not started |

## What was completed just now

Confirmed (did not re-run) that Slurm job **1563934** (29-task array, submitted in the prior session, completed before this one started) finished BLASTn for all 29 pools, then pulled and tabulated the results that the prior session's API error cut off before reporting.

## Inputs

- `results/assemblies/<pool>_Trinity.fasta` — the 29 per-pool Trinity assemblies from Stage 03.
- `work/blastdb/paper_viruses.fasta` (→ BLAST db `work/blastdb/paper_viruses`) — the ground-truth reference set: viral accessions from Table 1 of Ruiz-Padilla et al. 2021, fetched from GenBank.
- `config/pools.tsv` — SRR → BioSample → pool-name mapping (drives the Slurm array index → pool lookup).

## What the script does (`scripts/real_04_viral_id.slurm`)

For each of the 29 pools:
1. `seqkit seq -m 1001` — keep only contigs > 1,000 nt (paper's own cutoff).
2. `blastn` of those contigs against `paper_viruses` (evalue < 1e-10, max 5 hits/query).
3. Log contig counts (total, >1000nt, with-a-viral-hit) to the Slurm `.out` log and append a row to `docs/run_manifest.tsv`.

## Outputs

- `results/04_viral_id/<pool>_vs_paper_viruses.tsv` × 29 — per-contig BLASTn hit table (`qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen stitle`).
- `docs/run_manifest.tsv` — one row per pool recording contigs >1000nt and contigs-with-a-hit counts, tool version (blastn 2.17.0+).

## Results vs. the paper (Section 5 sanity check)

| Metric | Paper (Ruiz-Padilla 2021) | This run (raw BLASTn hits, pre-curation) |
|---|---|---|
| Contigs > 1,000 bp assigned to mycoviruses | 1,269 (670 BCS, 599 BCI) | **1,818** (1,237 BCS, 581 BCI) |

Per-pool contig-with-viral-hit counts:

```
BCI1=74  BCI2=52  BCI3=29  BCI4=38  BCI5=52  BCI6=19  BCI7=47  BCI8=64  BCI9=62  BCI10=65  BCI11=56  BCI12=23   (BCI total = 581)
BCS1=39  BCS2=41  BCS3=57  BCS4=29  BCS5=12  BCS6=43  BCS7=40  BCS8=43  BCS9=45  BCS10=43  BCS11=71  BCS12=61
BCS13=94 BCS14=166 BCS15=211 BCS16=123 BCS17=119                                                            (BCS total = 1,237)
```

**Read with caution — this is not an apples-to-apples number yet:**
- These are *raw* per-pool BLASTn hit counts, not dereplicated/curated contigs. The paper's 1,269 figure is *after* their own curation; our Stage 05 (dereplication at 90% identity/length + manual EVE/host-contamination filtering) hasn't run yet, so some inflation (isoforms, fragments, overlapping Trinity "genes" hitting the same virus) is expected and will shrink once Stage 05 runs.
- BCS is notably over paper (1,237 vs 670) and BCI is close but slightly under (581 vs 599). The BCS excess is concentrated in BCS14/15/16/17 (166/211/123/119 hits) — these are the same four pools already flagged in `docs/deviations.md` for the rRNA-removal anomaly (BCS17 kept far more non-rRNA read mass than other pools after Stage 02 cleaning, and BCS15/16 produced unusually large assemblies: 118,926 and 129,116 total contigs vs a ~35–56k norm for the rest). More retained material → bigger assembly → more raw hits. The existing investigation (ENA/SRA metadata check) found BCS17's recovered virus signal is real and matches a virus the paper itself isolated from that exact pool, so this looks like extra material riding along, not contamination replacing signal — but it's worth re-checking after Stage 05 curation whether these four pools still look anomalous in contig count once dereplicated.

## Why this step matters

Stage 04 is the first point where "contigs" become "candidate viruses" — it is the gate between raw assembly output (tens of thousands of contigs per pool, mostly host transcripts) and everything downstream (curation, abundance mapping, phylogeny, VHAMSTeR host calls all operate only on what survives this filter). Getting the contig>1000nt + BLASTn-hit set right now means every later stage works with the right candidate list instead of either missing real viruses or dragging along host sequence.

## Still open — needs your input before Stage 04 is fully done

CLAUDE.md Section 6, Stage 04 specifies **two** screens, and only the first is done:
1. ✅ BLASTn against the paper's own 109/92-virus reference set (done, this report).
2. ⬜ **DIAMOND blastx against NCBI nr** — for taxonomic profiling of all contigs and to help separate real viruses from endogenized viral elements / host sequence.

Step 2 means downloading and DIAMOND-formatting NCBI nr (hundreds of GB) and running blastx across ~29 pools × tens of thousands of contigs. Per the ground rules in CLAUDE.md ("ask before submitting any job that requests > 8h, > 128GB or a GPU"), I'm stopping here rather than kicking that off — see the question below.

Also per CLAUDE.md: *"Work stage by stage... stop for review before the next stage"* — so I'd like your sign-off before moving to Stage 05 (dereplication/curation) regardless of how we resolve the nr question.

There's also one harmless leftover in the Slurm queue: job `1561105_26` — a stale Trinity array task from before the read-ID bug fix, stuck `PENDING (DependencyNeverSatisfied)` since it can never run. It costs nothing sitting there, but I didn't cancel it myself (job cancellation needs your go-ahead); run `scancel 1561105_26` whenever convenient, or tell me to.
