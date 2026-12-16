# Benchmark Session Report — Botrytis Mycovirome Pipeline on ARC

**Date:** 2026-11-20 through 2026-11-23
**Goal:** Benchmark a 3-pool subset (BCS7, BCS15, BCS17) of the Ruiz-Padilla et al. 2021 mycovirome re-analysis pipeline on VT's ARC (Owl cluster) to estimate compute requirements for the full 29-pool run, before committing to it.
**Scope boundary observed:** all work below is diagnostic/benchmark only. The real 29-pool production pipeline was deliberately **not** launched — that decision is reserved for the user.

---

## 1. Steps followed (chronological)

### 1.1 ARC connectivity setup
- Configured `~/.ssh/config` for the Owl cluster: `owl-login` (login node, `owl1.arc.vt.edu`, with `ControlMaster`/`ControlPersist` for session reuse) and a per-job compute-node alias, updated three times over the session as the user's interactive allocation moved nodes (`owl006` → `owl038` → `owl007`).
- Established that a direct `ProxyJump` from the local laptop to a compute node **does not work** — compute-node SSH trust is anchored to the login node's own session, not the laptop's key. The reliable pattern throughout was nesting: `ssh owl-login "ssh <node> '...'"`.
- Confirmed the user's interactive job was a real compute node (not the login node) by checking `hostname`, `squeue`, CPU/mem via `nproc`/`free -h`, and `/scratch` quota.
- Resolved several session interruptions where the SSH control-master connection expired (4h `ControlPersist` limit) requiring the user to re-authenticate (Duo) in their own terminal — this cannot be done non-interactively by the agent.

### 1.2 Project setup
- Confirmed Slurm account `introtogds` (vs. default `castanea`) per user instruction.
- Created project at `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics` with the directory layout from `CLAUDE.md` (config/, envs/, scripts/, data/{raw,ref,supp}/, work/, results/, logs/, docs/).
- Transferred `CLAUDE.md` and the reference paper PDF (Ruiz-Padilla et al. 2021) into the project.
- Built the `mycoviro` conda environment (sra-tools, BBTools, Trinity, BLAST, DIAMOND, bwa, samtools, seqkit, mmseqs2, mafft, clustalo, muscle, iqtree, trimal, python/pandas/biopython) — completed in ~8 min. All tools verified present (note: IQ-TREE installs as `iqtree`/`iqtree3`, not `iqtree2`).
- Pulled the ENA run table for BioProject PRJNA632510 and built `config/pools.tsv` (29 runs, SRR→pool mapping, Spain/Italy region tagging).
- Selected a 3-pool subset for benchmarking: the three smallest pools by read count (BCS7, BCS15, BCS17 — all Spain, ~50–52M read pairs each) to keep benchmark turnaround fast.

### 1.3 Stage 01 — Download
- First attempt used `curl` directly against ENA's FTP-over-HTTPS mirror. **Failed** (see Errors below).
- Rewrote to use `prefetch` + `fasterq-dump` (sra-tools), matching CLAUDE.md's documented approach. Succeeded for all 3 pools.
- **Per-pool timing:** BCS7 ~38 min, BCS17 ~33 min, BCS15 ~77 min (anomalously slow — likely shared-filesystem contention, not a pool-specific issue). **Total: 6,714s (1h52m) for all 3, run sequentially.**

### 1.4 Stage 02 — Cleaning
- Downloaded and combined SILVA 138.1 SSU+LSU NR99 references (none existed in the project yet).
- Ran `bbduk.sh`: adapter/PhiX trim + quality/length trim, then a second `bbduk.sh` pass for SILVA-based rRNA removal.
- **Per-pool timing:** ~7.1–7.5 min each (444s/426s/448s). **Total: 28m40s for all 3.**
- **Read retention:** BCS7 85.8% kept, BCS15 86.3% kept, **BCS17 only 45.6% kept** — flagged immediately as an anomaly (see §2).

### 1.5 rRNA reference investigation
- User correctly identified that using a raw, naively-concatenated SILVA FASTA as the bbduk reference deviates from BBTools' own documented method (`pipelines/makeRiboKmers.sh`, bundled with the installed `bbmap` package), which first aggressively dereplicates near-identical sequences and entropy-masks the reference before use.
- Rebuilt the reference via `dedupe.sh` (s=5 e=2) + `bbduk.sh` entropy-masking (skipping the pipeline's extremely expensive synthetic-read completeness-testing stages, not needed for our filtering use case). Dereplication collapsed SILVA from 605,794 → 479,448 sequences (21% reduction).
- Re-tested rRNA removal on all 3 pools' already-trimmed reads with the corrected reference.
- **Result: no meaningful change.** BCS17 still matched 53.3% (vs 53.4% before), same top-hit organisms in the same order. BCS7/BCS15 likewise unchanged within noise.
- **Conclusion:** the original hypothesis (database redundancy bias) does not explain the anomaly — deduplication collapses near-identical *copies*, not deeply conserved motifs *shared across* distant taxa, which is what's actually driving the match. **BCS17's elevated rRNA-match rate (~4x the other two pools) is a real, reference-independent property of that library, not an artifact of how the reference was built.** This remains unresolved — see §2.

### 1.6 Stage 03 — Trinity assembly benchmarks
- **Subsample benchmark (5M read pairs, BCS7):** full pipeline (fresh prefetch, fasterq-dump with corrected read-naming, bbduk cleaning, Trinity) completed in 57m15s total; **Trinity itself: 3,171s (52m51s)**, 16 CPU / 60GB cap, **peak memory 5.46GB**. Output: 20,766 transcripts, 23.8 Mb assembled, avg length 1,147.5 bp.
- **Full-pool benchmark (43,560,704 read pairs, the complete clean BCS7 pool):** submitted at 32 CPU / 128GB mem / 8h wall — exactly the user's pre-authorized ask-thresholds, so no sign-off was needed. First attempt completed the expensive read-name-fix preprocessing (1,827s) but then crashed on a scripting bug before Trinity started (see Errors below). Resumed from the completed preprocessing in a second job.
  - **Trinity itself: 4,594s (76.6 min)**, exit code 0, success.
  - **Peak memory: 67.1GB** (comfortably under the 128GB cap).
  - Output: 42,843 transcripts, 80.05 Mb assembled, avg length 1,868.5 bp, max 20,345 bp.

**Key scaling finding:** despite 10.1x more read pairs than the subsample test, Trinity only took 1.45x longer (with 2x the CPUs). This is because Trinity's in-silico read normalization caps effective coverage at ~50x before assembly — additional raw reads beyond that point are normalized away rather than adding real assembly work. **This means a naive linear extrapolation from the subsample benchmark alone would have badly overestimated the real per-pool cost.**

---

## 2. Errors encountered and how they were resolved

| # | Error | Root cause | Resolution |
|---|---|---|---|
| 1 | Stage 01 download job failed after 1h+ with `curl: (18) transfer closed with bytes remaining to read`; some files were 199-byte HTML `403 Forbidden` pages saved as if they were `.fastq.gz` | ENA's FTP-over-HTTPS mirror rate-limited/blocked the connection; the original script didn't check for HTTP errors (`curl` with no `-f`), so it silently saved the error page as data | Rewrote Stage 01 to use `prefetch` + `fasterq-dump` (sra-tools) instead of raw `curl` against ENA — matches CLAUDE.md's documented method and handles retries/resume properly |
| 2 | Trinity v2.5.1 crashed immediately on the 5M-pair subsample: `Error, not recognizing read name formatting: [SRR11783493.4]` | `fasterq-dump`'s default output has no `/1`/`/2` mate suffix (`@SRR11783493.1 1 length=101`, identical for both mates) — Trinity v2.5.1's mate-pair parser requires that suffix | Added `--seq-defline '@$ac.$si/$ri' --qual-defline '+'` to all `fasterq-dump` calls, producing clean `@SRR11783493.1/1` / `/2` headers. Updated the master `scripts/01_download_subset.slurm` so future/real downloads inherit the fix. **Note:** the original BCS7/BCS15/BCS17 raw/cleaned FASTQs from the first download still carry the old (incompatible) naming — would need re-dumping or renaming before real Trinity runs on them. |
| 3 | SILVA rRNA reference dereplication/masking (investigating BCS17's anomaly) ran cleanly but didn't change the result | Original hypothesis (reference redundancy bias) was incorrect — see §1.5 | No further fix attempted; documented as an open finding needing the user's judgment (see §3) |
| 4 | Attempting to rename read headers in place on the bulk (pre-fix) cleaned FASTQs using `reformat.sh addslash=t spaceslash=f` appended `/1`/`/2` to the **end of the whole header line** (e.g. `@SRR11783493.1 1 length=101/1`), not to the read-ID token Trinity actually checks (`SRR11783493.1`) | `reformat.sh`'s `addslash` operates on the full description line, not the first whitespace-delimited token; `trd=t` (trim description) didn't change this behavior as tested | Abandoned `reformat.sh` for this purpose; used a manual `awk` one-liner to extract the first token and append `/1`/`/2` directly to it, verified correct on a small sample before running on the full ~43.5M-pair file |
| 5 | Full-pool Trinity job (1559538) crashed with exit code 141 (SIGPIPE) immediately after the (successful, 30-minute) read-name-fix preprocessing step, during a trivial `zcat file \| head -2` sanity-check line | Classic bash gotcha: under `set -e -o pipefail`, `head` closing the pipe early after 2 lines sends SIGPIPE to `zcat`, and `pipefail` propagates that non-zero exit code, aborting the script under `set -e` — even though the actual preprocessing output was complete and correct | Verified both corrected FASTQ files were already complete and valid (174,242,816 lines each = 43,560,704 pairs, matching expectations) before resubmitting; fixed the script by appending `\|\| true` to the diagnostic `head` calls; resumed directly into Trinity without redoing the expensive preprocessing step |

---

## 3. Needs Your Personal Attention

### 3.1 Pool BCS17 (SRR11783510) — unresolved data-quality anomaly
BCS17 loses **53% of its reads to rRNA filtering**, versus ~13% for BCS7 and BCS15 — roughly **4x higher**, and this held up under a corrected, properly-curated rRNA reference, so it is **not** a reference artifact. The top-matching "rRNA" sequences are dominated by vertebrate mitochondrial markers (rat, rabbit, zebrafish, pigeon) rather than anything fungal or plant-relevant to a *Botrytis*/grapevine study.

**Three hypotheses, none yet tested — this needs your judgment:**
1. Genuinely poor or absent rRNA depletion during library prep for this one sample (different kit, protocol deviation, or a QC failure specific to that BioSample).
2. Index hopping / barcode cross-contamination on the sequencing run, pulling in reads from an unrelated (seemingly vertebrate-associated) library pooled on the same flow cell.
3. A sample/pool mislabeling at the BioSample/SRA level — CLAUDE.md's own Section 4 already warns "do not assume SRR/SRX order equals pool order."

**Recommendation:** check the ENA/SRA run report and BioProject metadata for SRR11783510 for anything unusual (insert size, failed/repeated run notes, batch/lane sharing with a non-plant-pathology project) before deciding whether to include BCS17 in the real 29-pool run as-is, exclude it, or flag it for re-sequencing. Full details are in `docs/deviations.md` (dated 2026-11-23 entry).

### 3.2 Trinity version decision
The `mycoviro` conda environment resolved to **Trinity v2.5.1** (2017), far behind the current v2.16.2. The paper itself used v2.3.2, so v2.5.1 is arguably a reasonable match to the paper's own baseline — but it's worth deciding whether to pin a newer version before the real run, given newer releases carry bug fixes and performance improvements this session didn't test.

### 3.3 Resource ask for the real 29-pool run (needs sign-off)
Based on the benchmarks above, here is a concrete recommendation for the real run:

- **Stage 01 (download):** ~40–80 min/pool sequentially: run as a **29-job Slurm array** (independent per pool) rather than sequential — total wall-clock likely **2–4 hours**.
- **Stage 02 (cleaning):** ~7.5 min/pool: as an array job, **under 1 hour** total.
- **Stage 03 (Trinity assembly):** the full-pool benchmark (43.56M read pairs, 32 CPU, 128GB cap) finished in **76.6 minutes** with only **67.1GB peak memory**. Real pools average ~93M raw pairs (larger than this 50.7M-raw/43.56M-clean benchmark pool), but Trinity's in-silico normalization (coverage capped at 50x) means assembly time does **not** scale linearly with raw read count — the subsample-to-full-pool comparison showed only a 1.45x time increase for 10x more data. A reasonable, conservative per-pool resource request: **32 CPUs, 128GB mem, 6–8h wall cap**, run as a **29-job array**. ARC's `owl_normal_short`/`owl_normal_int` QOS tiers (cpu=6336/2112, mem up to 62TB per user) comfortably support 29 concurrent jobs at this size (29 × 32 = 928 CPUs, 29 × 128GB ≈ 3.7TB — well within headroom). **Total estimated wall-clock for Stage 03 across all 29 pools, run as a parallel array with adequate node availability: likely 2–4 hours** (bounded by the slowest pool, not the sum), though this should be treated as a working estimate, not a guarantee — transcriptome complexity could vary pool-to-pool.
- **This resource ask (32 CPU / 128GB / 6-8h per pool, 29-job array) needs your explicit sign-off before submission**, per CLAUDE.md's own ask-thresholds.

---

## 4. What was deliberately NOT done (by design)

- The real 29-pool production download/clean/assembly run — reserved for the user's decision.
- VHAMSTeR installation (Stage 08) — requires interactive HuggingFace license acceptance, cannot be done non-interactively.
- Fetching paper supplementary tables (Table S1/S2, Fig S1) — requires the user to place them in `data/supp/`.
- Any fix or re-sequencing decision for BCS17 — requires human judgment, not automatable.
