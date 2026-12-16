# Stage 07 (taxonomy and phylogeny) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does

Per CLAUDE.md Section 6: for each virus family/clade, extract RdRp proteins, add reference sequences from the paper's trees (GenBank accessions printed in Figs 4, 5, 7, 9, 11, 12), align, trim, and run IQ-TREE — then specifically check that the binarnavirus clade (BcBNV1/2/3/5) comes out separate from true narnaviruses and Matryoshka RNA virus 1, exactly as the paper found.

## Method

1. **RdRp/segment identification (`07a_extract_rdrp.py`).** For 79 of our 91 curated virus_ids (single-segment), the RdRp is reliably the one complete-CDS ORF Stage 05c already predicted. For the 12 multi-segment virus_ids, the RdRp-bearing segment is *not always the longest one* — confirmed directly against the paper's Fig 10 and body text for the one surprising case, *Botrytis cinerea* mycovirus 4 (BcMyV4), where the RdRp sits on RNA3, not the longest segment RNA1. All 12 segment calls are hardcoded from the paper's explicit per-virus domain descriptions (not OCR'd digit-by-digit from Table 1, to avoid silent transcription errors — see `docs/deviations.md`). Output: 89 of 91 curated viruses got one RdRp/Rep protein each (2 excluded — see below).
2. **Reference sequence collection.** Read the actual paper PDF's Figs 4, 5, 7, 9, 11A, 11B, and 12C at high resolution (re-rendered at 600 DPI for legibility — the inline PDF render was too small to transcribe dozens of small accession numbers reliably) and transcribed every external (non-*Botrytis*-sample) reference tip: **251 accessions** across 7 clade groups matching the paper's own figure organization.
3. **Reference download (`07c_fetch_references.py`).** Fetched each reference's translated CDS directly from its GenBank record via `efetch -db nuccore -id ACC -format fasta_cds_aa`, auto-selecting the correct annotated protein by keyword (RNA-dependent RNA polymerase / nonstructural polyprotein / replicase / Rep, etc.) when a record had more than one CDS (e.g. phage genomes, togaviruses). **251/251 succeeded, zero failures.**
4. **Clade assembly (`07d_build_clade_fastas.py`).** Combined our own RdRp proteins with the matching reference set into one FASTA per clade, grouped exactly as the paper's own figures group them (mitovirus+botourmiavirus; narnavirus+leviviridae; ssRNA+ misc [alpha-like/umbra-like/flexi-/tymo-]; ssRNA- [Mononegavirales/Bunyavirales-related]; partitivirus+other bisegmented dsRNA; botybirnavirus/totiviridae/quadriviridae; ssDNA).
5. **Alignment and tree-building (`real_07e_align_tree.slurm`, 9-task Slurm array, job 1621878).** `mafft --auto` alignment → `trimal -automated1` trimming → `iqtree -m MFP -B 1000 -alrt 1000` (ModelFinder best-fit model selection + 1,000 ultrafast bootstrap + 1,000 SH-aLRT replicates — CLAUDE.md's own pre-approved deviation from the paper's three manually-fixed models). All 9 tasks completed, zero failures, 37s–6m43s each.
6. **Rooting and validation (`07f_validate_and_report.py`).** IQ-TREE's ML search is unrooted by design (confirmed empirically: the first validation attempt gave a nonsensical 25-leaf "MRCA" for 4 tips until this was fixed). Rooted each tree on a deep external outgroup where our reference set included one (Leviviridae for narna_levi, Togaviridae for ssRNA_misc, Aspiviridae for ssRNA_neg, Circoviridae for ssDNA — all matching the paper's own figure layout), midpoint-rooted the rest.

## Results

| Clade | Total seqs (ours + refs) | Best-fit model | Status |
|---|---|---|---|
| mitovirus_botourmia | 67 (33+34) | Q.PFAM+G4 | tree built, midpoint-rooted |
| narna_levi | 25 (6+19) | Q.PFAM+I+R3 | tree built, rooted on Leviviridae |
| ssRNA_misc | 47 (11+36) | Q.PFAM+R4 | tree built, rooted on Togaviridae |
| ssRNA_neg | 77 (14+63) | Q.PFAM+F+R5 | tree built, rooted on Aspiviridae |
| dsRNA_partiti | 32 (5+27) | Q.PFAM+R4 | tree built, midpoint-rooted |
| dsRNA_toti_quad | 41 (6+35) | Q.PFAM+R4 | tree built, midpoint-rooted |
| ssDNA | 40 (3+37) | Q.PFAM+G4 | tree built, rooted on Circoviridae |
| hypovirus_fusarivirus | 9 (9+0) | LG+G4 | tree built, midpoint-rooted (no paper reference figure available — see deviations) |
| endornavirus | 2 (2+0) | n/a | aligned only — too few sequences (n=2) for a meaningful bootstrap tree |

**2 curated viruses excluded from phylogeny** (no comparable clade in any of the 6 reference figures, and both already flagged in Stage 06 as undetected in every pool): VG0073 (*Colletotrichum gloeosporioides* polymycovirus virus 1) and VG0074 (Cucumber mosaic virus strain Trk7).

## Validation: binarnavirus clade test (CLAUDE.md's explicit check)

> "Check that the binarnavirus clade (BcBNV1/2/3/5) is separate from true narnaviruses and Matryoshka RNA virus 1."

**Result: PASS.** The rooted narna_levi tree places BcBNV1/2/3/5 in a clean 6-taxon clade together with *exactly* the two non-*Botrytis* relatives the paper's own Fig 5 places in the same "Binarnaviridae/Binarnavirus" bracket (*Cladosporium tenuissimum* narnavirus 1, *Alternaria tenuissima* narnavirus 1) — and nothing else. This clade is completely separate from both Matryoshka RNA virus 1.1/1.2 and the true-narnavirus group (*Botrytis cinerea* narnavirus 4, *Fusarium poae* narnavirus 1, Wilkie narna-like virus 2, both *Saccharomyces cerevisiae* narnaviruses, Point-Douro narna-like virus). This exactly reproduces the paper's reported topology.

As a bonus data point, our one nr-anchored narnavirus-like candidate not in the paper's own reference set, *Heterobasidion* narna-like virus 1, landed in neither the binarnavirus nor the true-narnavirus clade — it falls in the same loosely-resolved intermediate group as Matryoshka RNA virus and the Wilkie/*Phytophthora*/*Leptomonas* narna-like sequences, consistent with it being a distinct lineage from a different fungal host genus.

## Outputs (`results/07_phylogeny/`)

- `our_rdrp_proteins.fasta` / `our_rdrp_meta.tsv` — 89 curated RdRp/Rep proteins with clade assignment.
- `ref_proteins/<clade>.fasta` — 251 downloaded reference proteins, one file per clade.
- `clades/<clade>.fasta` — the 9 combined alignment-ready input FASTAs.
- `trees/<clade>.aln.fasta`, `.trim.fasta`, `.treefile`, `.rooted.treefile`, `.iqtree` (full IQ-TREE log with model selection and support values) for each of the 8 clades with enough sequences for a tree.
- `clade_summary.tsv` — the results table above in TSV form.

## Caveats

- ModelFinder + ultrafast bootstrap was used instead of the paper's three manually-fixed substitution models (CLAUDE.md's own pre-approved deviation).
- Hypovirus/fusarivirus and endornavirus trees have no paper reference accessions, because those phylogenies are in supplementary Figs S5F/S4C — outside CLAUDE.md's explicitly listed Figs 4/5/7/9/11/12 — and the supplementary PDF wasn't available locally. These two trees show only our own sequences' relationships to each other, not to the paper's broader taxonomic context.
- Tree topologies beyond the specific binarnavirus test case were not individually re-validated clade-by-clade against every one of the paper's claims (e.g. the Botourmiaviridae genus subdivisions, Victorivirus placement) — the full rooted trees are available in `results/07_phylogeny/trees/*.rooted.treefile` (standard Newick) for closer inspection if useful, e.g. in FigTree or iTOL.

Next CLAUDE.md stage: 08 (VHAMSTeR host prediction) — not started, needs user go-ahead.
