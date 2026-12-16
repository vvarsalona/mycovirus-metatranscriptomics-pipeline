# Stage 08 (VHAMSTeR host prediction) — Completion Report

**Date:** 2026-12-02
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does

Per CLAUDE.md Section 7: run the independent, unpublished VHAMSTeR classifier (Grigson/Neri/Roux 2026 preprint; combines NTv3 genomic-language-model embeddings with genome-architecture and protein-homology/geNomad features, 5-fold ensemble) on our own curated mycoviruses, on the paper's own deposited GenBank sequences for the same viruses, and on a small set of known-host control viruses — to independently sanity-check the host assignments (all nominally *Botrytis cinerea*-infecting) that Stages 01–07 are built on, using a completely different method (a genomic-sequence classifier) from the read-mapping/phylogenetic evidence used so far.

## Method

1. **Installation.** Installed `vhamster` v1.4.1 (bioconda) into a new conda env (the preferred `mamba` route failed with `EnvironmentNotWritableError` on the shared base env; worked around with `conda create -n vhamster`, which succeeds for user-writable named envs). Ran `vhamster-install-models` to fetch the 5-fold ensemble weights, calibration file, and geNomad marker database (Zenodo), all to the project filesystem (not the shared conda env's site-packages). The NTv3 base transformer (`InstaDeepAI/NTv3_650M_pre`) is a **gated** HuggingFace model: per CLAUDE.md, you accepted its licence and authenticated yourself (`hf auth login`) on ARC directly — I never saw or handled your token. `mmseqs2` (required at runtime for geNomad marker search) had to be separately installed into the `vhamster` env.
2. **Input construction.**
   - `my_curated.fasta` (106 seqs) — our own Stage 05 curated contigs, one per genome segment, headers `virusID|segment|pool`.
   - `paper_curated_109.fasta` (103 seqs) — the paper's own deposited GenBank sequences for the same viruses, deduplicated by exact sequence MD5 from an original 129-header download (26 were RefSeq/original-accession duplicate pairs for the same sequence; see `docs/deviations.md`).
   - `controls.fasta` (6 seqs) — known-host reference viruses spanning all 5 VHAMSTeR classes (plant, animal, prokaryote, fungi, protist), each host-verified directly against its live GenBank record before trusting it (catching one case of taxonomic-name drift, GQ365709, exactly as CLAUDE.md warned could happen).
3. **Smoke test** (no shipped example data exists in the installed package — substituted a 2-sequence subset of our own already-verified controls; see `docs/deviations.md`). First attempt (16GB RAM) was OOM-killed mid-run — geNomad's marker search cost is dominated by the size of its 138,539-marker database, not the query, so even 2 sequences need substantial RAM. Fixed at 64GB. (A first attempt was also mistakenly run directly on the login node rather than as a Slurm job — caught and corrected after 36 minutes of sustained CPU use; all later runs went through `sbatch`.)
4. **Production run.** CPU-only (your explicit choice), Slurm array job (3 tasks, 128GB/8cpu/4h each), one task per input set. All three completed successfully.
5. **Parsing (`scripts/08g_parse_vhamster.py`).** Merged all three runs' genome-level predictions with our Stage05/07 metadata (virus_id, segment, pool, genome_type, phylogenetic clade) into `results/08_vhamster_calls.tsv` (215 rows).

## Results

### Q1 — Accuracy vs. expectation (all are nominally fungal, *Botrytis*-associated)

| Dataset | n | Domain=Eukaryote | Host=Fungi (fraction) |
|---|---|---|---|
| ours (my_curated) | 106 | 105/106 (99%) | 85/106 (**80.2%**) |
| paper (paper_curated_109) | 103 | 101/103 (98%) | 86/103 (**83.5%**) |
| controls (known hosts, 5 domains) | 6 | — | domain-level 6/6 correct; fine host-level 2/6 clearly correct, 1/6 disputed ground truth, 3/6 wrong |

**Domain-level** (Eukaryote vs. Prokaryote/Archaea) is essentially perfect — the handful of "Prokaryote" calls below are a specific, reproducible pattern, not noise (see Q2). **Fine-grained host-level ("which Eukaryote class")** is much weaker and very uneven across genome architecture:

| Clade (ours) | n | Fungi fraction |
|---|---|---|
| mitovirus_botourmia | 33 | **100%** |
| dsRNA_toti_quad | 11 | **100%** |
| hypovirus_fusarivirus | 9 | **100%** |
| endornavirus | 2 | **100%** |
| dsRNA_partiti | 9 | 89% |
| narna_levi | 10 | 90% (1 Prokaryote) |
| ssRNA_neg | 16 | **50%** |
| ssRNA_misc | 11 | **36%** |
| ssDNA | 3 | **0%** |

Genome type tells the same story: dsRNA (100%), ssRNA(+) (89%), ssRNA(−) (50%), unknown/ambiguous ORF type (63%), **ssDNA (0%, 0/1 in "ours"; corroborated by all 3 ssDNA-architecture entries across ours+paper, see Q2)**.

### Q2 — Informative disagreements (named attention points)

- **BcBV1 / bocivirus 1 (VG0007):** Low-confidence and segment-inconsistent. Segment 1: Fungi (0.47 ours / Plant 0.59 paper); segment 2: Animal (0.43 ours) / Fungi (0.42 paper); segment 3: Fungi (0.39/weak both). Every call across both independently-built datasets sits below 0.6 confidence — this looks like genuine, reproducible model uncertainty for this virus's genome architecture, not a pipeline artifact.
- **BcssDV1 / ssDNA virus 1 (VG0066):** Called **Plant** (0.64 ours / 0.67 paper) — consistently wrong in both independent builds. This matches a clean, **reproducible blind spot for ssDNA genomes**: all 3 ssDNA-architecture entries in our own curated set (VG0018, VG0066, VG0091) call Animal or Plant, never Fungi, and the independent control virus GQ365709 (a real fungi-infecting ssDNA genomovirus) was *also* misclassified as Plant in the smoke test. Four-for-four. VHAMSTeR's training data for ssDNA/CRESS-DNA viruses is very likely dominated by plant-geminivirus and animal-circovirus references, with little or no fungal ssDNA representation — this looks like a real model limitation, not noise, and any ssDNA host call from this model should be treated with low trust.
- **ourmia-like / umbra-like / alpha-like / tymo-like / deltaflexi-like viruses:** These split across two of our phylogenetic clades (Stage 07), and the two clades behave completely differently. True ourmia-like viruses cluster in `mitovirus_botourmia` and get a perfect 100% Fungi call. But umbra-like, alpha-like, tymo-like, deltaflexi-like, and "virus F"/flexivirus entries fall in `ssRNA_misc`, which is the **weakest clade in the whole analysis (36% Fungi, 11 viruses)** — most calls sit at or barely above a 50/50 coin-flip, and more often lean Plant than Fungi (e.g. Heterobasidion alpha-like virus 1 → Plant 0.69; two Sclerotinia umbra-like viruses → Plant 0.62–0.68). This is a named attention point in CLAUDE.md and the data bears it out clearly.
- **Binarnaviruses BcBNV1/2/3/5 (VG0003–VG0006), segment 1 vs. segment 2:** A sharp, fully reproducible pattern across **both** our assembly and the paper's independent GenBank deposits. Segment 1 reliably calls Fungi at moderate-high confidence (0.66–0.77) for all 4 viruses in both datasets. Segment 2 is consistently much weaker (0.36–0.55) and for **BcBNV3 specifically flips the whole domain call to Prokaryote** — independently, in *both* our assembly (0.75) and the paper's own deposited sequence (0.68) for that exact same segment. This is a real, biologically plausible signal, not a bug: Binarnaviridae is itself described (including by the Ruiz-Padilla paper) as structurally related to small RNA bacteriophages (Leviviridae) — our own Stage 07 phylogeny used Leviviridae as the rooting outgroup for this exact clade — so segment 2 carrying phage-like structural/capsid architecture is consistent with real evolutionary history, not pipeline error.
- **BcNV4 / Botrytis cinerea narnavirus 4 (VG0036):** A true (non-bisegmented) narnavirus, used here as an internal control for the binarnavirus finding above. Calls Fungi consistently (0.66 ours / 0.64 paper) with no segment-2-style instability — exactly as expected, since a true narnavirus has no second, phage-like segment. This supports reading the binarnavirus segment-2 effect as segment-specific, not an artifact of the narna_levi clade as a whole.
- **ssRNA(−) bunya-like viruses (`ssRNA_neg` clade):** Weak overall (50% Fungi, the second-weakest clade). Notably, *Botrytis cinerea orthobunya-like virus 1* (VG0047) is called **Plant** consistently and at moderate-high confidence (0.70 ours; 0.55 and 0.73 across the paper's two deposited copies of the same virus) — reproducible across 3 independent sequences, not noise. Likely reflects a real training-data imbalance (far more plant-infecting bunya-like viruses characterized than fungi-infecting ones) rather than a signal error in our assemblies.

### Q3 — Segment consistency / ours-vs-paper discordance

Of our 106 curated sequences, 91 virus+segment combinations have a matching independently-deposited counterpart in the paper's own GenBank set. Comparing predicted host for these matched pairs: **86/96 compared rows agree (90%)**. Every one of the 10 disagreements occurs where at least one side's confidence is already below ~0.59 — i.e., discordance between our assembly and the paper's deposit tracks the model's own uncertainty, not random noise or a sign that one of the two input-construction pipelines is flawed. This is a reassuring internal-coherence check: VHAMSTeR doesn't flip confidently-called viruses between our build and the paper's build.

### Q4 — Training-set leakage check

**Inconclusive — documented, not resolved.** Checked the VHAMSTeR GitHub repo (`github.com/susiegriggo/VHAMSTeR`) and its README: it documents only the three downloadable components (ensemble weights, geNomad DB, NTv3 base model) and ships a single unrelated *E. coli* phage test file — no training/validation/test accession manifest is published, and neither the README nor the preprint's abstract mentions Botrytis, mycoviruses, or Ruiz-Padilla et al. 2021. The full preprint text (bioRxiv) could not be retrieved (rate-limited) to check its Methods/Data Availability section, the one place a training accession list would plausibly live. Since the Ruiz-Padilla sequences are public GenBank records and VHAMSTeR is a general-purpose, broad-training-data classifier, **leakage cannot be ruled out** — the "paper" dataset's accuracy here should be read as an observational comparison, not a guaranteed held-out validation.

### Q5 — Score calibration vs. genome length/completeness

Weak correlation between sequence length and confidence (Pearson r = 0.08 for host confidence, 0.10 for domain confidence, across all 215 sequences). Mean confidence by length bin: <1kb unmeasured, 1–2kb: 0.60, 2–4kb: 0.67, 4–8kb: **0.71 (highest)**, >8kb: 0.65. There is no strong, exploitable length-calibration effect — genome **architecture/clade identity is a far stronger driver of confidence than raw length**: mitoviruses are short (~2.5kb) but get very confident, correct Fungi calls, while ssDNA genomes are comparably short but get confident, *wrong* calls. The per-clade breakdown in Q1/Q2 is the much more informative lens than sequence length for judging which calls to trust.

### Q6 — Optional extension (VHAMSTeR on excluded Stage04 contigs)

Not run — this was marked optional in CLAUDE.md and is additional scope beyond the core validation; available on request if useful.

## Outputs (`results/08_vhamster/`, `results/08_vhamster_calls.tsv`)

- `my_curated.fasta` / `my_curated_meta.tsv`, `paper_curated_109.fasta` / `paper_curated_109_meta.tsv`, `controls.fasta` / `controls_verification.txt` — the three input sets.
- `vhamster_models/` — installed model/database files (fold_0–4, geNomad DB, calibration file, cached NTv3 base model).
- `{paper_curated_109,my_curated,controls}_out/` — raw VHAMSTeR outputs per set (`*.genomes.tsv`, `*.folds.tsv`, `*.model_scores.tsv`, `*.features.tsv`, `*.viral_marker_genes.tsv`, `*.log`).
- `results/08_vhamster_calls.tsv` — the merged, analysis-ready table (215 rows) joining all three runs with Stage05/07 metadata.
- `seq_lengths.tsv` — header→sequence-length lookup used for the Q5 calibration check.

## Caveats

- Fine-grained host classification (vs. the reliable domain-level Eukaryote/Prokaryote call) should be read with real skepticism for ssDNA genomes (confirmed blind spot), the `ssRNA_misc` clade (ourmia-adjacent umbra/alpha/tymo/deltaflexi-like viruses), and `ssRNA_neg` (bunya-like viruses) — all three are named attention points in CLAUDE.md and all three independently show weak, low-confidence, systematically-biased calls in this run.
- The binarnavirus segment-1-vs-segment-2 split and the BcBNV3-segment-2 Prokaryote flip are reproducible across two fully independent sequence builds (ours and the paper's) and are read here as a real biological/evolutionary signal (phage-like architecture of Binarnaviridae), not a bug — but this is an inference, not a certainty.
- Training-set leakage for the "paper" comparison set could not be ruled out (Q4) — treat its accuracy numbers as observational, not a strict held-out benchmark.
- No length/completeness-based score-calibration correction is warranted (Q5) — don't discount low-confidence calls on short/partial sequences more than the per-clade pattern already tells you to.
- VHAMSTeR is itself an unpublished, new preprint tool; all of the above should be treated as hypotheses about *this model's* behavior, not as independent confirmation or refutation of the underlying biology from Stages 01–07.

Next CLAUDE.md stage: none outstanding from this list — Stage 08 was the last stage specified. Let me know if you'd like the Q6 extension run, or a closer look at any specific clade/virus.
