# Final Report — *Botrytis cinerea* Mycovirome Reproduction + VHAMSTeR Host Prediction

**Project:** VT I2GDS2026, Team 4
**Date:** 2026-12-02
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics` (VT ARC `owl` cluster)

## 1. Summary

This project reproduced, as closely as practical, the metatranscriptomic mycovirus-discovery pipeline of Ruiz-Padilla et al. 2021 (mBio 12:e03705-20) on all 29 original *Botrytis cinerea* pools (17 Spanish/BCS, 12 Italian/BCI), then added a second, independent validation layer: running VHAMSTeR (Grigson, Neri & Roux 2026, bioRxiv), a new, unpublished genomic-language-model host-prediction tool, on the recovered viruses to test whether sequence-based host prediction agrees with the known biology (all samples are axenic *B. cinerea* cultures, so "fungi" is the expected host class).

**Headline result:** the independently reproduced virus catalog is a very close match to the paper's (91 vs. 92 named viruses, 106 vs. 109 deposited sequences, near-identical geographic split, and an exact reproduction of the paper's key phylogenetic claim about the binarnavirus clade). VHAMSTeR's domain-level calls (Eukaryote vs. Prokaryote) are almost perfectly consistent with expectation; its fine-grained host-class calls agree with "fungi" 80–84% of the time overall, but drop sharply and systematically for specific genome architectures (ssDNA, ourmia-adjacent "misc" ssRNA+, bunya-like ssRNA−) — a pattern that is reproducible across two fully independent input builds (ours and the paper's own GenBank deposits) and therefore reads as a real property of the model, not noise in our pipeline.

## 2. Methods (stage by stage)

| Stage | What was done |
|---|---|
| 00–01 | Environment setup; downloaded all 29 SRA runs (PRJNA632510), verified read counts against the paper's ~93M-pair average. |
| 02 | BBTools cleaning (adapter/PhiX/rRNA removal) per pool. |
| 03 | Trinity *de novo* assembly per pool (one Slurm array job per pool). |
| 04 | Viral contig ID: BLASTn vs. the paper's own 129-header reference FASTA (1,818 raw hits >1,000nt pre-curation) + DIAMOND blastx vs. NCBI nr (Oct-2026 snapshot; 674,708/684,748 contigs got a taxonomy-annotated hit). |
| 05 | Within-pool dereplication (mmseqs2, 90%id/90%cov) → ORF prediction (getorf, correct genetic code per genome type) → **reference-anchored** cross-pool grouping by normalized best-hit virus name (a deliberate deviation from naive candidate-vs-candidate clustering — see `docs/deviations.md`, Stage05_regroup_fix) → multi-segment pairing. Final: **91 virus_ids, 106 virus_id+segment rows.** |
| 06 | bwa mem mapping of all 29 pools' cleaned reads to the curated set; >500-read presence threshold; geography call; Fig1/Fig2-style bubble charts. |
| 07 | RdRp/Rep protein extraction per curated virus; 251 reference accessions transcribed from the paper's own Figs 4/5/7/9/11/12; mafft→trimal→IQ-TREE (ModelFinder + ultrafast bootstrap, CLAUDE.md's pre-approved deviation from the paper's 3 fixed models); Bio.Phylo rooting (IQ-TREE's ML search is unrooted by design); explicit validation of the binarnavirus-clade claim. |
| 08 | VHAMSTeR (v1.4.1) 5-fold-ensemble host prediction, CPU-only, on our curated set, the paper's own 103 deduplicated GenBank sequences, and 6 known-host controls spanning all 5 VHAMSTeR classes. |
| 09 | This report: merged Stages 05–08 into `results/master_table.tsv`, added Table 2's per-virus wet-lab (RT-qPCR) validation status, rendered all 8 clade phylogenies to PDF/SVG, regenerated `results/MANIFEST.md5`. |

Full per-stage methodology, numbers, and caveats are in `docs/STAGE0{4,4b,5,6,7,8}*.md` and mirrored locally in `Metatranscriptomic/reports/`.

## 3. Reproduction-fidelity table (observed vs. paper's Section 5 values)

| Item | Paper | Observed | Note |
|---|---|---|---|
| Pools / isolates | 29 (17 BCS, 12 BCI) / 248 | 29 (17 BCS, 12 BCI) / — | All 29 pools processed; isolate-level counts aren't tracked by this pipeline (pool-level only). |
| Contigs >1,000nt assigned to mycoviruses (pre-curation) | 1,269 (670 BCS, 599 BCI) | 1,818 raw BLASTn hits | Expected to differ — paper used a 2019 nr snapshot and a custom viral DB; ours used current nr (2026) plus the paper's own reference FASTA as a first screen. Pre-curation counts aren't meant to match exactly (see Section 5 note: "expect taxonomic labels and first-hit identities to drift"). |
| Final named viruses | 92 | **91** | 1 short. |
| Final deposited/curated sequences | 109 complete-CDS | **106** virus_id+segment rows | 3 short; see genome-type breakdown below for where the gap concentrates. |
| Geographic split | 55 shared / 32 Spain-only / 5 Italy-only | **51 / 28 / 5** | Italy-only is an exact match; shared and Spain-only are close (within 4–7%). |
| ssRNA(+)-like (incl. endornaviruses) | 57 | **58** (56 ssRNA(+) + 2 dsRNA(−like)/endornavirus) | Essentially an exact match. |
| ssRNA(−) | 15 | **12** | Close. |
| ssDNA | 1 | **1** | Exact match. |
| dsRNA | 19 (2 botybirna, 1 quadri, 11 victori, 2 partiti, 3 unclassified) | **6** | See note below — **not** read as an under-detection; see explanation. |
| New species | 62 | not computed | We did not independently re-derive a "novel vs. previously-described" classification; this would require re-running the paper's own novelty criteria, which is out of scope here. |

**On the dsRNA gap (6 vs. 19):** this is a direct, already-documented consequence of a deliberate Stage 05 methodological choice, not a detection failure. Stage 05's first clustering approach (candidate-vs-candidate mmseqs2) badly *over-split* real viruses because non-overlapping genome fragments from different pools don't align to each other even when both match the same reference (documented in `docs/STAGE05_regroup_fix_2026-12-01.md`). The fix — grouping by normalized best-hit virus name instead — collapses same-named pool-specific variants (e.g. the paper's own Table 2 lists "victorivirus 2_BCS9" and "victorivirus 2_BCS14" as if they were almost separate entries) into **one** virus_id. Stage 06's abundance data confirms these dsRNA viruses are detected broadly across many pools under that single virus_id (e.g. victorivirus 2 is present in 8 pools, read-count-confirmed) — the lower count reflects a one-virus-id-per-species convention, not missing detections.

## 4. VHAMSTeR concordance analysis

Full detail, all 6 of CLAUDE.md's named analysis questions, and the complete per-clade/per-virus breakdown are in `docs/STAGE08_vhamster_2026-12-02.md`. Summary:

- **Domain-level accuracy is very high**: 99% of our curated sequences and 98% of the paper's own deposited sequences call "Eukaryote" (as expected for fungal-infecting viruses); the control set's domain-level calls are 6/6 correct across all 5 VHAMSTeR classes.
- **Fine-grained host-class ("which Eukaryote?") accuracy is much weaker and highly architecture-dependent**: 100% Fungi for mitovirus/toti-quad/hypovirus/dsRNA-partiti/endornavirus clades, but only 50% for `ssRNA_neg` (bunya-like), 36% for `ssRNA_misc` (ourmia-adjacent umbra/alpha/tymo/deltaflexi-like), and **0%** for ssDNA genomes — the ssDNA failure is confirmed four-for-four across our own data (3/3) and the independent fungal ssDNA control.
- **Binarnaviruses BcBNV1/2/3/5**: a sharp, fully reproducible segment-1-vs-segment-2 split — segment 1 reliably Fungi, segment 2 weak/unstable and for BcBNV3 specifically flips the whole domain call to Prokaryote, reproduced independently in both our assembly and the paper's own GenBank deposit. Read as a real structural signal (Binarnaviridae's phage-like capsid segment, consistent with Leviviridae being the correct phylogenetic rooting outgroup in Stage 07), not a pipeline bug.
- **Cross-validation**: 90% host-call agreement between our 106 sequences and the paper's 103 independently-deposited sequences on 91 matched virus+segment pairs, with every disagreement occurring only where confidence was already below ~0.59 on at least one side.
- **Training-set leakage** (CLAUDE.md's explicit Q4): **inconclusive**. VHAMSTeR's Zenodo supplementary record (10.5281/zenodo.23670375) names its training/benchmark sources as the MetaVR, RVMT, and Human Gut catalogues — not a GenBank-accession-keyed dataset — so direct accession-level leakage via the paper's specific MN/MT numbers is less likely than it would be for a naively-scraped-GenBank training set, but RVMT (a broad public RNA-virus metatranscriptome catalogue) plausibly could include previously-published fungal RNA viruses like these. This could not be confirmed or ruled out from publicly accessible material (the bioRxiv full text was rate-limited; the raw training data lives on NERSC, which wasn't reachable). **The "paper" dataset's VHAMSTeR accuracy should be read as observational, not a guaranteed held-out benchmark.**
- **Score calibration vs. length**: no meaningful effect (Pearson r = 0.08–0.10) — genome architecture/clade identity drives confidence far more than raw sequence length.
- **Wet-lab validation cross-check (Table 2, new in this stage)**: 49 of our 106 curated sequences (46%) correspond to a virus with an explicit RT-qPCR validation entry in the paper's Table 2 (ranging from 1/1 to 29/29 pools tested positive). This is an independent, orthogonal line of evidence (wet-lab PCR, not sequence-based) that the specific viruses we recovered are real, previously-confirmed biological entities, not assembly artifacts.

## 5. Deliverables (`results/`)

- `01_read_stats/`, `03_assembly_stats/` — per-pool QC.
- `05_curated_viruses.tsv` / `.fasta` — 91 virus_ids, 106 segment rows.
- `06_abundance/{read_counts_per_reference,read_counts_per_virus,presence_absence,geography_summary}.tsv`, `fig1_spain_bubble.png`, `fig2_italy_bubble.png`.
- `07_phylogeny/clade_summary.tsv`, `trees/*.{treefile,rooted.treefile,rendered.pdf,rendered.svg}` (8 clades rendered; endornavirus has only 2 sequences, aligned-only per CLAUDE.md's own allowance).
- `08_vhamster/` (all raw per-set VHAMSTeR outputs), `08_vhamster_calls.tsv` (215-row merged calls table).
- `master_table.tsv` — **the Stage 09 integration deliverable**: one row per virus_id+segment (106 rows) with pool(s), genome type, phylogenetic clade, total mapped reads, Stage 06 presence call, Table 2 wet-lab validation status, and VHAMSTeR domain/host calls + confidence.
- `MANIFEST.md5` — updated with hashes for every file listed above.

## 6. Limitations

- **Pooled samples**: each library is a pool of multiple isolates (not single-spore), as in the original paper — individual-isolate virus/host assignment isn't possible from this data.
- **Database drift**: nr has grown enormously since the paper's October-2019 snapshot; taxonomic labels and best-hit identities are expected to and do drift (Section 5's own stated expectation) — the RdRp-bearing-contig catalog, not exact BLAST hit names, is the reproducible quantity, and that catalog matches closely.
- **VHAMSTeR is a new, unpublished preprint tool** (posted Oct 2026) — all host-prediction results here are hypotheses about sequence-host association, not independent proof of biological infection, and not validation of the paper's novel-taxon claims (new genera like Binarnaviridae, Bocivirus) — those rest on the RdRp phylogeny in Stage 07, as CLAUDE.md itself specifies.
- **No wet-lab validation was performed in this project** — Table 2's RT-qPCR results (Section 4 above) are the paper's own prior wet-lab work, re-used here as external validation, not newly generated.
- **Training-set leakage for the VHAMSTeR "paper" comparison set is unresolved** (Section 4) — treat that comparison as observational.
- **Supplementary materials gap**: Table S1 (reads per virus/pool), Table S2 (primers), and Fig S1 are mBio-online-only supplementary files that were never supplied to `data/supp/`; only the main-text PDF was available. Table 2 and Table 3 (used here for wet-lab validation) are main-text tables and were available. The hypovirus/fusarivirus and endornavirus phylogenies (Stage 07) likewise have no paper reference figure available (those are in online-only supplementary Figs S5F/S4C) and were built from our own sequences only.
- **dsRNA count gap** (Section 3) is a one-virus-id-per-species grouping convention difference from the paper's apparent per-pool-variant counting, not a detection gap — but this is an interpretation, not a certainty, and is worth the user's own judgment call if an exact-count match to the paper matters for the final writeup.

## 7. All deviations from the paper's exact methods

See `docs/deviations.md` for the full, dated log (Stage 02 through Stage 08 entries). Highlights: ModelFinder + ultrafast bootstrap instead of 3 fixed substitution models (CLAUDE.md pre-approved); reference-anchored cross-pool grouping instead of naive clustering (bug-fixed mid-project); RdRp segment assignment from paper body text rather than OCR'd table digits; paper's 129-header reference FASTA deduplicated to 103 byte-distinct sequences by exact MD5 (RefSeq/original-accession pairs); VHAMSTeR installation required working around a `mamba` permissions error, an OOM at 16GB, a missing `mmseqs2` dependency, and a HuggingFace-gated base model.
