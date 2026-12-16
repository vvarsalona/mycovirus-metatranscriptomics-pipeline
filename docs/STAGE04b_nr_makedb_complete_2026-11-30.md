# Stage 04b (NCBI nr DIAMOND database) — Completion Report

**Date:** 2026-11-30
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`
**Cluster:** VT ARC `owl` partition, `ssh owl-login`

Companion to `STAGE04b_nr_kickoff_report_2026-11-30.md` (same step, covers why this exists and what was planned — this doc covers what actually happened and the results).

## What was completed

Both jobs from the kickoff report finished successfully:

1. **Job 1611420** (download) — COMPLETED in 3h17m47s. `nr.gz` (200,016,146,013 bytes), `prot.accession2taxid.FULL.gz` (27,080,206,118 bytes), and `new_taxdump.tar.gz` all downloaded and **checksum-verified** against NCBI's own published `.md5` files — no corruption.
2. **Job 1612648** (DIAMOND makedb) — originally submitted as job 1611421 on `owl_normal_long` QOS, but the scheduler gave it a ~19-hour queue-wait estimate (competing for a 32-CPU/300GB slot on a busy long-job queue). You chose to cancel and resubmit on `owl_normal_short` QOS instead (same resources, 8h cap) — this started within ~15 minutes rather than the next day, and **COMPLETED in 1h50m39s** total wall time.

## Inputs

- `data/ref/nr_db/nr.gz` — NCBI's full non-redundant protein database (FASTA, gzipped).
- `data/ref/nr_db/prot.accession2taxid.FULL.gz` — protein accession → taxid mapping (diamond's `--taxonmap`).
- `data/ref/nr_db/nodes.dmp`, `names.dmp` — NCBI taxonomy tree (diamond's `--taxonnodes`/`--taxonnames`).

## Output

- `data/ref/nr_db/nr.dmnd` — 374,845,061,533 bytes (~349 GiB). Verified with `diamond dbinfo`:

  | Metric | Value |
  |---|---|
  | Database type / format | Diamond database, format v3, build 189 |
  | Sequences | 707,028,945 |
  | Letters | 272,881,947,790 |
  | Accessions in database | 1,179,410,983 |
  | Database accessions mapped to taxid | 1,153,768,202 (97.8%) |
  | Database sequences mapped to taxid | 692,597,648 (97.9%) |

  The ~2% of accessions without a taxid mapping is expected (normal lag between nr and the accession2taxid snapshot) and doesn't block the blastx screen — unmapped hits just won't carry a taxonomy label.

## Why this matters

This is the reference resource the actual Stage 04 "DIAMOND blastx against nr" screen (CLAUDE.md Stage 04 step 2) searches against. Nothing downstream was waiting on this except that one screen, but that screen is the only independent taxonomic check in the whole pipeline — it's what lets Stage 04 step 3 separate real viral contigs from host (*B. cinerea*) sequence or other contamination, and it's the step that can catch viruses absent from the paper's 2021 reference set.

## A process note worth keeping in mind for later heavy jobs

The QOS choice mattered more than the raw resource request: identical `--cpus-per-task=32 --mem=300G` request went from a ~19h queue wait on `owl_normal_long` to starting in ~15 minutes on `owl_normal_short` (same account, same partition, just the QOS/time-limit tier changed). For any future job that's expected to finish well inside 24h, `owl_normal_short` is worth trying first even if `owl_normal_long`'s time budget feels "safer" — the long-tier queue was simply more congested.

## What's next

The actual Stage 04 blastx screen needs to run all 29 pools' contigs > 1,000 nt (684,748 contigs total, already sitting in `work/blastdb_filtered/<pool>_contigs_gt1000.fasta` from the earlier BLASTn-vs-paper-viruses step) against this 349 GiB / 707M-sequence database. That's a much bigger search space per query than the earlier BLASTn-vs-92-virus screen, so I don't want to guess a 29-task array's resource/time request blind. I'd like to benchmark on one pool first (smallest by contig count, BCS17 at 17,930 contigs) before committing the full array — see the question to you below.
