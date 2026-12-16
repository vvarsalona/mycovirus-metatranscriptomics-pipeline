# Progress Report — Session 2 (Stage 04 + Full 3-Pool Trinity Benchmark)

**Date:** 2026-11-23 (continuation of the same day's earlier benchmarking, see `docs/SESSION_REPORT_2026-11-23.md` for Stages 01-03's first pass)
**Status: COMPLETE.** All three subset pools (BCS7, BCS15, BCS17) now have full-pool Trinity assemblies and a viral-ID validation pass. This report supersedes the "in progress" version written mid-benchmark.

---

## 1. What was done this round

### 1.1 Built a reliable ground-truth viral reference
The paper's Table 1 (listing all 109 deposited mycovirus sequences) is printed **rotated 90° across multiple PDF pages**. Several pages extracted cleanly, but the first table page rendered garbled/unreliable text. Rather than risk transcribing wrong accession numbers by eye (explicitly against CLAUDE.md's "never fabricate accession numbers" rule), we queried NCBI's E-utilities directly:
- Found the paper's PubMed record (PMID 33975945) and used `elink` to pull **all 129 GenBank nucleotide records linked to that publication** — a complete, authoritative list straight from GenBank metadata, no OCR involved.
- Fetched all 129 sequences into `data/ref/paper_viruses.fasta` (681 kb total, avg length 5,281 bp). Some entries are RefSeq-curated duplicates of original submissions, which is harmless for a BLAST reference database.

### 1.2 Stage 04 benchmark — viral contig identification (BCS7)
Ran BLASTn of BCS7's full-pool Trinity assembly (24,294 contigs >1,000 nt) against the 129-sequence ground-truth set:
- `makeblastdb`: 2s. `blastn`: 1s. (Both trivial — a 129-sequence reference is not a meaningful bottleneck; the paper's full Stage 04 also calls for DIAMOND blastx against all of NCBI nr, which is a far larger undertaking not yet attempted.)
- **Result: 46 contigs matched 20 distinct, named, paper-published Botrytis/Sclerotinia mycoviruses at 91-98% identity** — mitoviruses (1, 3, 4, 5, 6, 7, 9), hypoviruses (3, 5), ourmia-like viruses (6, 7, 8, 15, 16, 17), alpha-like virus 1, mycovirus 4, and negative-stranded RNA virus 7/8.
- **This is a genuine, qualitative validation that the pipeline — even running on Trinity v2.5.1 with all the bugs worked through so far — recovers real, biologically correct mycoviral sequences**, not assembly noise.
- (BCS15/BCS17 assemblies were not yet run through this same BLASTn check as of this report — quick to do, ~seconds per pool, same reference DB. Worth doing as a follow-up if useful.)

### 1.3 Completed full-pool Trinity assemblies for all 3 subset pools

**Final consolidated 3-pool Trinity comparison:**

| Pool | Read pairs | Trinity time | Peak memory | Transcripts | Total length | Clusters (Butterfly) |
|---|---|---|---|---|---|---|
| BCS7 | 43,560,704 | 4,594s (76.6 min) | 67.1 GB | 42,843 | 80.1 Mb | ~18,400 |
| BCS17 | 23,826,937 | 7,991s (2h13m) | **123.3 GB** | 77,439 | 67.9 Mb | ~85,300 |
| BCS15 | 45,098,488 | 13,623s (3h47m) | 67.1 GB | 118,606 | 88.4 Mb | ~150,000 |

All three completed successfully (exit code 0), well within the 32 CPU / 128GB mem / 8h wall cap used throughout.

### 1.4 Two findings — one retracted, one refined

**Retracted:** Initially it looked like BCS17's high cluster count (~85,300 vs. BCS7's ~18,400) might signal its rRNA-filtering anomaly (more diverse contaminating sequence → more clusters). This did not hold up: BCS15, which has **no** rRNA anomaly, has the **highest** cluster count of all three (~150,000). Cluster count is clearly **not** a reliable proxy for the BCS17 data-quality issue.

**Refined, with the now-complete data:** Cluster count correlates reasonably well with **wall time** (BCS7 ~18.4k clusters → 77 min; BCS17 ~85.3k → 2h13m; BCS15 ~150k → 3h47m — roughly monotonic, more clusters takes longer). But it does **not** predict **peak memory**: BCS15 has by far the most clusters (~150,000) yet used the **same, modest** 67.1 GB as BCS7, while BCS17 — with far fewer clusters than BCS15 — used nearly double that (123.3 GB, within ~5GB of the 128GB cap). This means peak memory is likely driven by the size/complexity of a small number of unusually large or densely-connected individual graph components, not by the total number of clusters. **This actually makes BCS17's elevated memory use a more specific and interesting anomaly signal than before** — it suggests BCS17 may contain one or a few atypically large, complex assembly graphs (plausibly consistent with real contaminating sequence forming a large chimeric component), rather than simply "more diverse data" in general. This would be worth investigating directly (e.g., checking the size distribution of Chrysalis graph components for BCS17) if pursuing the anomaly further — not yet done.

---

## 2. Status: all jobs complete

All three Trinity benchmark jobs (BCS7, BCS15, BCS17) finished successfully. Output locations:
- `work/trinity_fullpool/trinity_out.Trinity.fasta` (BCS7)
- `work/trinity_fullpool_BCS15/trinity_out.Trinity.fasta` (BCS15)
- `work/trinity_fullpool_BCS17/trinity_out.Trinity.fasta` (BCS17)
- Stats: `results/03_assembly_stats/fullpool_{BCS7,BCS15,BCS17}_*.tsv`

The BCS15 job in particular (1559971) ran as a fully independent Slurm batch job and completed on its own schedule, unaffected by any interactive session changes during this benchmarking round — confirming that pattern works reliably for unattended long-running jobs on ARC.

---

## 3. Errors encountered this round and how resolved

| # | Error | Root cause | Resolution |
|---|---|---|---|
| 1 | Stage 04 benchmark job (1559974) crashed with exit 141 (SIGPIPE) at its very last step | A `sort \| awk \| head -30` display pipeline — `head` closing the pipe early after 30 lines sends SIGPIPE upstream, and `set -e -o pipefail` propagates that as a script-aborting error. **This is the third time this exact bug class has appeared this session** (previously: a `zcat \| head -2` sanity check during the BCS7 full-pool Trinity run, and a similar issue earlier in Stage 01). | All real work (BLASTn, the output TSV, the summary counts) had already completed and written to disk *before* the crash — verified and confirmed complete manually. Appended the missing `docs/run_manifest.tsv` line by hand. **Lesson reinforced: any script with `set -e -o pipefail` needs `\|\| true` after every `head`/`less`/early-exiting pipe consumer** — this is now a recurring enough pattern that it should be a standing habit for any future script in this project, not something to rediscover each time. |

(No other new errors this round beyond what's already documented in `docs/deviations.md` and the earlier `docs/SESSION_REPORT_2026-11-23.md`. BCS15 and BCS17's full-pool Trinity runs both completed cleanly with zero errors.)

---

## 4. Ideas to optimize computing for the full 29-pool dataset

These are concrete, actionable recommendations based on what this subset benchmark actually revealed — to be considered before committing resources to the real run (not yet acted on):

1. **Peak memory is unpredictable from both read count AND cluster count — plan for the worst case, not the typical one.** BCS17 used 123.3 GB (within ~5GB of the 128GB cap) despite being the smallest pool by both read count and cluster count; BCS15, with far more reads and far more clusters, used only 67.1 GB. This means memory risk is likely driven by a small number of unusually complex individual graph components rather than any single metric we can easily measure in advance. **Recommendation: request generous memory headroom per pool for the real run (160-192 GB) as a safety margin, since neither pool size nor cluster count reliably predicts which pools will be memory-heavy.**

2. **Cluster count is a reasonable proxy for wall-time, not memory.** Use it (via a cheap Phase 1-only pre-check, see below) to estimate *time* budgets per pool, but don't use it to decide memory allocation.

3. **Consider a cheap Phase 1 pre-check for all 29 pools before committing to Phase 2 resource sizing.** Trinity can run through the Chrysalis checkpoint (clustering) relatively cheaply and resume later — this would give real cluster counts (useful for time estimates) for every pool before committing full Phase 2 (Butterfly) resources, without wasting that Phase 1 work.

4. **Parallelism is essential and now has 3 real data points.** Trinity-only times: BCS7 76.6 min, BCS17 2h13m, BCS15 3h47m. Running all 29 as a **Slurm array job** means total wall-clock is bounded by the *slowest* pool (plausibly 4-6+ hours based on this spread), not the sum of all 29 — reinforced further by this complete dataset.

5. **In-silico read normalization means raw sequencing depth beyond ~50x coverage contributes little extra assembly cost** — confirmed directly: a 10x increase in raw read pairs (5M subsample → 43.5M full pool, both BCS7) only increased Trinity time by 1.45x. Worth testing whether deliberately subsampling the real 29 pools to a fixed, generous coverage target (rather than keeping full native depth) could meaningfully speed up download and cleaning without hurting assembly quality, since Trinity discards the excess anyway.

6. **BCS17's rRNA anomaly costs real compute** — it still gets fully processed and assembled (77,439 transcripts, 2h13m, 123.3GB — the most memory-hungry of the three), without yet yielding confirmed-useful biological signal. Resolving (or excluding) it before the real run could reduce wasted compute on top of improving result trustworthiness. The refined memory-anomaly finding above (§1.4) gives a more specific, testable angle for investigating it further if desired.

7. **Consider upgrading Trinity** (currently v2.5.1 from 2017, vs. current v2.16.2) before the real run. Newer Trinity versions include known Chrysalis/Butterfly performance and memory optimizations — potentially meaningful given we're already seeing near-cap memory usage on some pools with the old version.

8. **Downstream stages (05-07) will need a separate, larger resource ask.** The paper's Stage 04 also calls for DIAMOND blastx against the *full* NCBI nr database (~300GB+), which is far heavier than the quick 129-sequence ground-truth comparison benchmarked here. This should be planned and sized as its own distinct resource request, not assumed to scale similarly to what's been tested so far.

---

## 5. What's still open / needs your attention

- **BCS17's unresolved rRNA anomaly** — still needs manual investigation (ENA/SRA metadata check for SRR11783510), as documented in `docs/deviations.md`. The refined memory-complexity finding (§1.4) gives a more specific angle (check for one or a few unusually large graph components) if you want to dig further computationally before resorting to metadata checks.
- **The memory-use unpredictability finding (§1.4, §4.1)** — arguably the single most important planning takeaway from this whole benchmarking exercise: neither read count nor cluster count reliably predicts peak memory, so the real 29-pool run's resource request should build in real safety margin rather than extrapolate from any one metric.
- **Trinity version upgrade decision** (v2.5.1 vs. v2.16.2) — still open from the earlier report.
- **Stage 04's full DIAMOND-vs-nr step** — not yet attempted; will need its own resource/storage ask.
- **Optional:** running the quick Stage 04 BLASTn viral-ID check on BCS15 and BCS17's assemblies too (same ground-truth DB, ~seconds), to confirm the pipeline recovers real viruses from all 3 pools, not just BCS7.

---

## 6. Session 3 update (new 8h compute allocation)

- Stage 04 viral-ID completed for all 3 pools: BCS15 matched 44 unique named paper viruses (168 contigs), BCS17 matched 38 (128 contigs, including "victorivirus 3-BCS17" -- a variant the paper itself isolated from this exact pool), on top of BCS7's earlier 20. Real mycoviral signal is confirmed intact in BCS17 despite its rRNA anomaly.
- BCS17 anomaly investigation via ENA/SRA metadata: no mislabeling found (consistently labeled "BCS17" everywhere, same submission batch/date/instrument as the other pools, no mixed-organism flags, unremarkable base composition). SRA does not publicly expose demultiplexing/barcode data, so index-hopping cannot be confirmed or ruled out from available records. Practical conclusion: both including BCS17 (with downstream per-contig viral filtering) and excluding it are now defensible options for the real run -- this is a judgment call for the user, not something further investigation will resolve. Full detail in docs/deviations.md.
- Trinity version decision: staying on v2.5.1 (already validated across all 3 pools; upgrading now would invalidate this session's benchmark numbers).
- DIAMOND-vs-nr: deliberately deferred -- large (~300GB+) resource/storage commitment, to be sized properly once the user is ready to commit to it.
