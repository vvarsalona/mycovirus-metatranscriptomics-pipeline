# Stage 09 (integration, figures, final report) — Completion Report

**Date:** 2026-12-02

## What this step does

Per CLAUDE.md Section 6/8: merge Stages 05–08 into one master table, render the remaining required figures (phylogenies as PDF/SVG, alongside the Newick treefiles), regenerate the project-wide `results/MANIFEST.md5`, and write `docs/report.md` — the project's single final deliverable, covering methods, a reproduction-fidelity table (observed vs. the paper's Section 5 expected values), the VHAMSTeR concordance analysis, and limitations. This is the last stage in CLAUDE.md's workflow.

## What was done

1. **`scripts/09a_build_master_table.py`** — merged `results/05_curated_viruses.tsv` (genome type, pools, geography), `results/06_abundance/*` (total mapped reads, >500-read presence), `results/07_phylogeny/our_rdrp_meta.tsv` (phylogenetic clade), and `results/08_vhamster_calls.tsv` (VHAMSTeR domain/host calls) into `results/master_table.tsv` (106 rows, one per virus_id+segment). Also added a new cross-check not present in any earlier stage: the paper's own **Table 2** (RT-qPCR wet-lab validation, extracted directly from the PDF's main text, not the unavailable online-only supplementary tables) — 49/106 of our curated sequences (46%) correspond to a virus with an explicit wet-lab-validated entry.
2. **`scripts/09b_render_trees.py`** — rendered all 8 of Stage 07's clade-level rooted trees (every clade except `endornavirus`, which has only 2 sequences and was aligned-only per Stage 07's own documented allowance) to PDF and SVG using Biopython's `Phylo.draw`, with our own curated tips marked and colored distinctly from reference tips. Spot-checked the `narna_levi` render directly — it reproduces the validated binarnavirus-clade topology clearly and legibly.
3. **`results/MANIFEST.md5`** — extended with md5 hashes for every Stage 01–09 final deliverable file (read stats, curated virus table/FASTA, abundance matrices, phylogeny treefiles/figures, VHAMSTeR calls, master table) — the original manifest only covered Stage 01 raw/cleaned FASTQ.
4. **`docs/report.md`** — the full final report: methods summary per stage, a reproduction-fidelity table (91 vs. paper's 92 named viruses; 106 vs. 109 sequences; 51/28/5 vs. 55/32/5 geographic split — Italy-only is an exact match; a documented, deliberate-methodology explanation for the one notable gap, dsRNA counts 6 vs. 19, driven by a one-virus-id-per-species grouping convention vs. the paper's apparent per-pool-variant counting), the full VHAMSTeR concordance summary (cross-referencing Stage 08's detailed findings), the new Table 2 wet-lab cross-check, deliverables list, and limitations.

## Key integration finding (new in this stage)

Of the 106 curated sequences, 49 (46%) match a virus with an explicit RT-qPCR validation entry in the paper's Table 2 — an independent, orthogonal (wet-lab, not sequence-based) line of evidence that the specific viruses this pipeline recovered are real, previously-confirmed biological entities. Two cases (binarnavirus 1 and 5) could only be matched at the whole-virus level, not per-segment, because Table 2 itself doesn't break those two down by segment — flagged honestly in `master_table.tsv`'s `table2_validation_note` column rather than guessed.

## Outputs

- `results/master_table.tsv` — the Stage 09 integration deliverable.
- `results/07_phylogeny/trees/*.rendered.{pdf,svg}` — 8 clade phylogeny figures.
- `results/MANIFEST.md5` — updated, project-wide.
- `docs/report.md` — the final project report.

## This was the last stage in CLAUDE.md's workflow

No further stage-review checkpoint is pending. Everything in CLAUDE.md Section 8's "definition of done" checklist is now in `results/`/`docs/`. Remaining open items are the two explicitly-optional/unresolved threads already flagged in `docs/report.md` Section 6 (Limitations): the VHAMSTeR training-leakage question (inconclusive, not resolvable with publicly accessible material) and the optional Stage 08 Q6 extension (VHAMSTeR on Stage 04's excluded contigs) — available on request.
