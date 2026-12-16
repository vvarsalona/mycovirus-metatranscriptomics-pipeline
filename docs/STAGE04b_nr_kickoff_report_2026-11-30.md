# Stage 04b (DIAMOND vs. NCBI nr) — Kickoff Report

**Date:** 2026-11-30
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`
**Cluster:** VT ARC `owl` partition, `ssh owl-login`

## What this step is and why it matters

CLAUDE.md Stage 04 step 2 calls for a DIAMOND blastx of all candidate contigs (and, separately, every assembled contig for MEGAN-style profiling) against NCBI nr. This is the independent, broad taxonomic cross-check that complements Stage 04's BLASTn-vs-paper-viruses screen (already done, see `STAGE04_blastn_report_2026-11-30.md`): BLASTn-vs-paper-viruses can only ever recover viruses the 2021 paper already knew about, using its reference set as the sole yardstick. nr is the only screen in the whole pipeline that can (a) catch viruses absent from that reference set, (b) give taxonomic labels refreshed since the paper's October 2019 nr snapshot, and (c) help Stage 04 step 3's job of separating real viral contigs from host (*B. cinerea*) sequence or other contamination that happens to score a Stage-04a hit.

You approved proceeding with the full nr database (not a lighter RefSeq-viral-only substitute) after I flagged the storage/compute cost.

## What was submitted

Two dependent Slurm jobs (second runs only if the first succeeds):

1. **Job 1611420 — `real_04b_download_nr.slurm`** (running now, started on node `owl070`)
   - Downloads from NCBI FTP into `data/ref/nr_db/`: `nr.gz` (full protein nr, 200,016,146,013 bytes per the server's own Content-Length — about 186 GiB compressed), `prot.accession2taxid.FULL.gz` (~27,080,206,118 bytes, the accession→taxid map DIAMOND needs for `--taxonmap`), and `new_taxdump.tar.gz` (~164 MB, source of `nodes.dmp`/`names.dmp` for `--taxonnodes`/`--taxonnames`).
   - Verifies each download against NCBI's own published `.md5` file before proceeding — if any checksum fails, the job exits non-zero (and the dependent makedb job then never runs, rather than silently building a database from a corrupt download).
   - Resources: 4 CPUs, 16 GB RAM, 12 h wall time (`owl_normal_long` QOS, 14-day cap) on `normal_q`. Actual bandwidth is unknown ahead of time, so 12 h is a safety margin, not an estimate of how long it'll actually take.
2. **Job 1611421 — `real_04c_diamond_makedb.slurm`** (queued, `--dependency=afterok:1611420`)
   - Runs `diamond makedb --in nr.gz --db nr --taxonmap prot.accession2taxid.FULL.gz --taxonnodes nodes.dmp --taxonnames names.dmp` to build the DIAMOND-formatted database with taxonomy baked in (so later `blastx` output can carry taxid/taxonomic lineage per hit, needed for Stage 04 step 3's host-vs-virus separation).
   - I confirmed the exact flag names by running `diamond makedb`/`diamond blastx` with no arguments on ARC first (they print their own usage) rather than guessing — `--taxonmap` accepts the 2-column `accession.version, taxid` format that `prot.accession2taxid.FULL.gz` actually ships (verified by peeking at the file's first bytes over HTTP range-request before committing to the download).
   - Resources: 32 CPUs, 300 GB RAM, 12 h wall time, same QOS/partition.

## Inputs

- Nothing from earlier pipeline stages yet — this step builds a standalone reference resource (`data/ref/nr_db/nr.dmnd`) that Stage 04's actual blastx screen (next sub-step, not yet submitted) will search the 29 pools' Stage-03 Trinity assemblies against.

## Outputs (once both jobs finish)

- `data/ref/nr_db/nr.gz`, `prot.accession2taxid.FULL.gz`, `nodes.dmp`, `names.dmp` — raw downloaded references, checksummed.
- `data/ref/nr_db/nr.dmnd` — the DIAMOND database used for the actual blastx screen.
- A `docs/run_manifest.tsv` row for each of the two jobs (tool, version, exact parameters).

## What's next (not yet submitted)

Once `nr.dmnd` exists, the actual per-pool `diamond blastx` screen (Stage 04 step 2 proper) runs as a 29-task array similar to the existing BLASTn array job, against every pool's contigs > 1,000 nt (reusing the `work/blastdb_filtered/<pool>_contigs_gt1000.fasta` files Stage 04a already produced). I'll check in once the database build completes and confirm the blastx array's resource request before submitting, since per-contig-set blastx against nr is the part most likely to actually consume the multi-hour budget you approved.

## Still open

- Harmless stale job `1561105_26` is still sitting `PENDING (DependencyNeverSatisfied)` in the queue — cancel with `scancel 1561105_26` whenever convenient.
