# Deviations from the paper / CLAUDE.md template

- 2026-11-20: PROJECT_ROOT and SCRATCH_ROOT point to the same path
  (/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics), a
  group GPFS-backed project filesystem, rather than splitting code/config
  (home) from bulk scratch. User's explicit instruction. 3.6PB free on
  /projects as of this date; revisit if quota becomes a constraint.
- 2026-11-20: Compute node access on ARC's Owl cluster requires nesting
  SSH through the login node (ssh owl-login then ssh <node> from inside
  that session) rather than a local ProxyJump, because node-to-node auth
  does not accept the laptop's personal key. Documented for reproducibility
  of any script that needs to reach a specific node.

- 2026-11-22: fasterq-dump default output uses bare read names
  (`@SRR11783493.1 1 length=101`) identical between R1/R2 mates, with no
  /1 or /2 suffix. Trinity v2.5.1 (the bioconda version pulled into the
  mycoviro env) requires that suffix to disambiguate mates and fails
  outright ("Error, not recognizing read name formatting") without it.
  Fixed by adding `--seq-defline '@$ac.$si/$ri' --qual-defline '+'` to
  every fasterq-dump call (scripts/01_download_subset.slurm updated
  2026-11-22, after the original 3-pool download had already completed
  without this flag). The original BCS7/BCS15/BCS17 raw FASTQs in
  data/raw/ still have the old naming; they will need to be
  re-fasterq-dumped (or renamed in place) before Trinity assembly is run
  on them for real -- the benchmark in Stage 03 re-downloaded a fresh,
  correctly-named copy of BCS7/SRR11783493 rather than fixing the
  existing bulk files, to avoid re-gzipping ~15GB unnecessarily.
- 2026-11-22: mycoviro env's bioconda Trinity resolved to v2.5.1 (2017),
  not latest (v2.16.1 as of Trinity's own version-check warning). Paper
  used v2.3.2, so 2.5.1 is a newer-but-still-old version and arguably an
  acceptable match to the paper's own (old) baseline; flagging because it
  is far behind current Trinity and may carry other fixed bugs/perf
  improvements. Revisit whether to pin a newer Trinity before the real
  29-pool run.

- 2026-11-23: [NEEDS USER ATTENTION] Investigated pool BCS17 (SRR11783510)'s
  anomalous rRNA-removal rate (53% of reads matched, vs ~13% for
  BCS7/BCS15). Initial hypothesis was that using a naive concatenated raw
  SILVA 138.1 SSU+LSU FASTA as the bbduk reference (rather than BBTools'
  own recommended curation, found in the installed bbmap package at
  pipelines/makeRiboKmers.sh: aggressive dedupe.sh s=5 e=2 + entropy
  masking before use) biased which top hit organism bbduk reports,
  given SILVA is very unevenly sampled across taxa (far more vertebrate
  mitochondrial entries than fungal ones).
  Tested this by rebuilding the reference via dedupe.sh (605,794 -> 479,448
  sequences, 21% collapsed) + bbduk entropy-masking, then re-running the
  rRNA-removal step on all 3 pools' existing trimmed reads
  (results/01_read_stats/<run>_bbduk_rrna_v2_stats.txt). Result: NO
  meaningful change for any pool (BCS17: 53.37% -> 53.32% matched, same
  top-hit organisms in the same order; BCS7/BCS15: likewise unchanged
  within noise). In hindsight this is expected -- dedupe.sh collapses
  near-identical *copies* of the same sequence, but cannot remove
  deeply-conserved motifs shared *across* distantly related taxa (rRNA/
  mitochondrial genes are ancient and conserved), which is what actually
  drives a shared k-mer between a Botrytis-pool read and a cataloged rat/
  rabbit/zebrafish SILVA entry. So the original hypothesis (reference
  redundancy bias) does not explain the anomaly, and the fix attempt did
  not resolve it.
  What the dedup test DOES establish, independent of which organism name
  bbduk attributes a match to: BCS17 has a robust, reference-independent
  ~4x higher rRNA-match rate than the other two pools (53% vs ~13%),
  which is a real property of that library, not a database artifact.
  This still needs direct human judgment before trusting BCS17 in the
  real run -- possible explanations not yet tested: (a) genuinely poor/
  absent rRNA depletion during library prep for that one sample
  (different kit, protocol deviation, or QC failure specific to that
  BioSample), (b) index hopping / barcode cross-contamination on the
  sequencing run pulling in reads from an unrelated (non-Botrytis,
  seemingly vertebrate-associated) library pooled on the same flow cell,
  or (c) a sample/pool mislabeling at the BioSample/SRA level (CLAUDE.md
  Section 4 already warns do not assume SRR/SRX order equals pool

  order" (CLAUDE.md Section 4). Recommend checking the ENA/SRA run report
  and BioProject metadata for SRR11783510 for anything unusual (e.g.,
  unusually low insert size, a note about a failed/repeated run, or
  batch/lane info shared with a non-plant-pathology project) before
  deciding whether to include BCS17 in the real 29-pool analysis as-is,
  exclude it, or flag it for re-sequencing.

- 2026-11-23 (update): Investigated BCS17/SRR11783510's rRNA anomaly via ENA/
  SRA public metadata (portal API filereport + full SRA XML via NCBI efetch).
  Findings: sample is consistently labeled "BCS17" / "Pool BCS17" across every
  available field (sample_alias, isolate, run_alias, library_name, submitter
  sample name) -- no sign of mislabeling at the metadata level. Submitted in
  the same batch (SUB7403488), same date (2020-12-02), same instrument
  (Illumina NovaSeq 6000) as BCS7 and BCS15, with no field distinguishing it
  as handled differently. Sample type "Mycelium", host "Vitis vinifera",
  organism tag "Botrytis cinerea" (tax_id 40559) -- no mixed-organism flag.
  Base composition (A 2.59B / C 2.67B / G 2.65B / T 2.62B, N-rate 0.003%) is
  unremarkable. SRA does not publicly expose per-read demultiplexing/barcode
  index assignments, so an index-hopping event on the sequencing flow cell
  (hypothesis b in the prior entry) cannot be confirmed or ruled out from
  public records -- only the original facility's raw BCL/demux data would
  show that, which we do not have access to.
  Separately, Stage 04 BLASTn viral-ID was run on BCS15 and BCS17's full-pool
  assemblies (previously only done for BCS7): BCS15 matched 44 unique named
  paper viruses (168 contigs), BCS17 matched 38 unique named paper viruses
  (128 contigs), including "Botrytis cinerea victorivirus 3-BCS17" -- a virus
  variant the original paper itself isolated from this exact pool. This shows
  BCS17's real mycoviral signal is intact and correctly recovered despite the
  rRNA anomaly; the extra/anomalous material appears to be additive
  contamination rather than a replacement of or interference with the real
  biological content.
  Conclusion: the anomaly remains unexplained at the root-cause level (most
  likely index hopping or incidental culture contamination, neither
  confirmable from available records), but it does not appear to compromise
  BCS17's usable viral discovery results. Recommend: either include BCS17 in
  the real run and rely on per-contig viral BLAST identification to exclude
  any genuinely non-fungal contigs downstream, or exclude it and rely on the
  other 28 pools -- both are now defensible options; this is a judgment call,
  not something more investigation will resolve further without access to
  the sequencing facility's raw demultiplexing records.

- 2026-12-01: Stage 07 (taxonomy/phylogeny) deviations:
  (a) Used IQ-TREE ModelFinder (`-m MFP`) to auto-select a best-fit
  substitution model per clade, plus ultrafast bootstrap (`-B 1000`) and
  SH-aLRT (`-alrt 1000`), rather than the paper's three manually-fixed
  models (VT+F+I+G4 / LG+F+I+G4 / WAG+F+I+G5) -- this is the deviation
  CLAUDE.md itself pre-approves ("ultrafast bootstrap is an acceptable
  documented deviation"). ModelFinder chose Q.PFAM-family models (+G4/+R4/
  +I+R3/+F+R5 variants) for 7 of 8 built trees and LG+G4 for the
  hypovirus/fusarivirus tree -- all are standard protein substitution
  models, none of the paper's three chosen models were excluded as options.
  (b) IQ-TREE's ML search is unrooted by design; the raw .treefile's root
  is an arbitrary trifurcation. Rooted each clade using Bio.Phylo
  afterward: on the deep external outgroup lineage when our reference set
  included one (Leviviridae phage for narna_levi, Togaviridae for
  ssRNA_misc, Aspiviridae for ssRNA_neg, Circoviridae for ssDNA -- all
  matching the paper's own figure layout), else midpoint-rooted
  (mitovirus_botourmia, dsRNA_partiti, dsRNA_toti_quad,
  hypovirus_fusarivirus -- no suitable external outgroup available in
  those reference sets).
  (c) The paper's hypovirus/fusarivirus phylogeny is in supplementary
  Fig S5F, and its endornavirus phylogeny in supplementary Fig S4C --
  outside CLAUDE.md's explicitly listed Figs 4/5/7/9/11/12, and the
  supplementary PDF was not available locally. Built trees for these two
  groups using only our own curated RdRp sequences (no paper reference
  accessions); endornavirus has only 2 curated sequences (VG0010, VG0011)
  so IQ-TREE/bootstrap was skipped entirely for it (aligned only).
  (d) Two nr-anchored curated "viruses" (VG0073 Colletotrichum
  gloeosporioides polymycovirus virus 1; VG0074 Cucumber mosaic virus
  strain Trk7) belong to families (Polymycoviridae; Bromoviridae/
  Cucumovirus) entirely absent from all 6 reference figures and
  phylogenetically unrelated to every other curated virus -- no
  comparable clade exists to place them in. Excluded from Stage 07's
  phylogenetic analysis (not deleted from the Stage 05 curated set). Both
  were already flagged in Stage 06 as undetected (<500 reads) in every
  pool, so this is a second, independent reason for scrutiny on these two
  specific candidates.
  (e) The 12 multi-segment viruses' RdRp-bearing segment was identified
  from the paper's own body text per-segment domain descriptions (not by
  OCR-transcribing Table 1's Conserved Domain column digit-by-digit, to
  avoid silent transcription error risk) -- verified directly against
  Fig 10 for the one surprising case, Botrytis cinerea mycovirus 4
  (BcMyV4), where the RdRp is on RNA3, not the longest segment RNA1.

## Stage 08 (VHAMSTeR host prediction) -- 2026-12-02

(a) **Ground-truth paper set is 103, not the paper's stated 109, sequences.**
  `data/ref/paper_viruses.fasta` (downloaded in Stage 04 for the BLASTn
  screen) has 129 headers, but only 103 are byte-distinct sequences by
  exact MD5 hash of sequence content. The other 26 headers are RefSeq
  (NC_...) / original-submission (MN.../MT...) accession pairs for the
  literal same deposited sequence (e.g. `NC_139204.1` and `MN839447.1`,
  both "Botrytis cinerea victorivirus 2 isolate BCS8_DN1217, complete
  genome", are byte-identical). Deduplicated by exact sequence content,
  keeping the non-RefSeq accession as primary when both exist (the
  paper's own originally-submitted accession) -- this leaves 103 distinct
  sequences, close to but not exactly the paper's stated 109. The 6-record
  gap was not chased further by re-downloading additional accessions from
  the paper's tables, since (i) it is a small gap relative to 109, (ii)
  the paper's own reported 109 may itself include a small number of
  partial/incomplete segment records not re-deposited as a clean FASTA,
  and (iii) guessing at additional accessions to force an exact 109 match
  would be exactly the "curve-fit toward paper's numbers" the user
  explicitly told us not to do. See `scripts/08b_build_paper_curated.py`.

(b) **No shipped example/test data in the vhamster conda/pip package.**
  CLAUDE.md calls for smoke-testing VHAMSTeR on its shipped example data
  before running real inputs. The installed package (`vhamster` v1.4.1,
  bioconda) is a single-file CLI with no bundled example FASTA (confirmed
  by searching the installed package's site-packages tree). Substituted a
  2-sequence smoke test built from our own already-built, host-verified
  `controls.fasta` (the smallest two control genomes, EU770623 and
  GQ365709) -- this is a minimal, fast, independently-verified input we
  already trust, functionally equivalent to a shipped example for
  confirming the CLI/model/database wiring works end-to-end.

(c) **mmseqs2 OOM-killed at 16GB; needed ~64-128GB even for a 2-sequence
  input.** VHAMSTeR's geNomad marker-gene search runs an mmseqs2 profile
  search of the query against the *entire* 138,539-marker geNomad
  database -- this cost is dominated by the database's size, not the
  query's, so even a 2-sequence/3-protein smoke test needs the same RAM
  as a much larger real run. First smoke-test submission (Slurm job
  1626752, `--mem=16G`) was OOM-killed mid-mmseqs-prefilter
  (`sacct` confirms `OUT_OF_MEMORY`, MaxRSS 16,112,180K at the 16G cap).
  Fixed by resubmitting at `--mem=64G` (job 1626762, succeeded, MaxRSS
  ~95.5GB peak for just 2 sequences); the three production runs
  (job 1626783) were submitted at `--mem=128G` and all completed
  (MaxRSS 181-221GB reported by `sacct`, i.e. over the requested 128G
  without being killed -- ARC's cgroup memory accounting/enforcement for
  this partition appears not to hard-kill strictly at the requested
  value, but 128G was specified as the safe target per CLAUDE.md's
  "ask before >128GB" threshold).

(d) **First smoke-test attempt was run directly on the `owl-login` login
  node, not as a Slurm job -- corrected mid-run.** The very first
  `vhamster-install-models` HuggingFace/Zenodo downloads were
  legitimately run on the login node in the background (network-bound,
  brief), which is reasonable login-node use. But the first VHAMSTeR
  *inference* smoke test was also launched directly on the login node via
  `nohup`, and the mmseqs2 geNomad marker search ran there for 36+ minutes
  at 200%+ sustained CPU before being noticed -- this is not acceptable
  shared-login-node etiquette for CPU-bound compute. Killed the
  login-node process immediately on discovering this and resubmitted the
  exact same step as a proper Slurm batch job. All subsequent VHAMSTeR
  runs (smoke test retry, production array) were submitted via `sbatch`
  to `normal_q`/`owl_normal_short`.

(e) **NTv3 base-model HuggingFace download required two attempts.** The
  first `vhamster-install-models` run hit an interactive
  "Do you agree to the NTv3 licence terms? [yes/no]" prompt with no
  terminal attached (it was launched via `nohup ... &`), which silently
  defaulted to "no" and skipped the base-model download while still
  reporting a false-positive "(checkmark) Base model(s) cached locally" in
  its summary (that check only verifies the directory exists, not that
  the actual weight file was downloaded -- confirmed by inspecting the
  cache directory, which held only a 7KB README and a set of empty
  `.lock`/`.metadata` placeholder files, not `flax_model.msgpack` or
  `model.safetensors`). Re-ran with `echo yes |` piped to the licence
  prompt (a non-secret, non-token confirmation already matching the
  licence terms the user had independently accepted on huggingface.co),
  which then hit a second, separate blocker: a 403 "Access to model
  InstaDeepAI/NTv3_650M_pre is restricted and you are not in the
  authorized list" error -- this is a manually-gated HuggingFace repo
  requiring the repo owner's approval of the access request, not an
  instant auto-approval. Blocked until the user confirmed their access
  request had been approved; re-ran `vhamster-install-models --only ntv3
  --force` afterward, which succeeded (verified by file size: both
  `flax_model.msgpack` and `model.safetensors` are ~2.6GB each, not
  placeholder files).

(f) **`mmseqs2` was not installed in the `vhamster` conda env** (the
  `conda create -n vhamster -c conda-forge -c bioconda vhamster -y`
  command used to work around the earlier `mamba`
  `EnvironmentNotWritableError` did not pull in `mmseqs2` as a dependency,
  even though VHAMSTeR's own `vhamster-install-models --help` output
  documents `mmseqs2` as a required runtime dependency for geNomad marker
  search). First smoke-test log line: `WARNING - mmseqs2 not found in
  PATH`. Fixed with `conda install -n vhamster -c bioconda -c conda-forge
  mmseqs2 -y` (installed mmseqs2 20.ae60e, bioconda build he833c27_0).

(g) **Training-set leakage check (CLAUDE.md's explicit question) is
  inconclusive, not resolved.** Checked the VHAMSTeR GitHub repo
  (github.com/susiegriggo/VHAMSTeR) README -- it documents only the
  ensemble-weights/geNomad-DB/NTv3-model downloads and ships a single
  unrelated *E. coli* phage test genome, with no training/validation/test
  accession manifest and no mention of Botrytis, mycoviruses, or
  Ruiz-Padilla et al. 2021 anywhere in the README or in the preprint's
  abstract. The full preprint text (bioRxiv, DOI 10.64898/2026.10.23.
  761443) could not be retrieved (rate-limited) to check its Methods/Data
  Availability section, which is the only place a training accession list
  would plausibly be. **This was not resolved either way.** Since the
  Ruiz-Padilla 2021 sequences are public GenBank records with fungal-host
  annotations, and VHAMSTeR is explicitly a general-purpose multi-domain
  classifier (likely trained on broad public viral databases), leakage
  cannot be ruled out. The "paper" dataset's apparent accuracy in this
  stage's results should therefore **not** be treated as a true held-out
  validation; it is reported as an observational comparison only.
