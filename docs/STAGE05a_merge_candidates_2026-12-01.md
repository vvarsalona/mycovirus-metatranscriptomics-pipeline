# Stage 05a (merge Stage 04 screens into candidates) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does and why it's the right first move in Stage 05

CLAUDE.md's Stage 05 starts from "within each pool, cluster [candidate] contigs at 90% nt identity over 90% length," but Stage 04 left us with two separate, differently-shaped hit tables (BLASTn-vs-paper-viruses and DIAMOND-vs-nr) rather than one candidate list. Before any clustering can happen, those two tables needed to be combined into one per-pool list of "this contig looks viral" contigs, each carrying the evidence that put it there — otherwise Stage 05's dereplication step would have nothing well-defined to cluster.

## Inputs

- `results/04_viral_id/<pool>_vs_paper_viruses.tsv` × 29 (BLASTn-vs-paper-viruses screen).
- `results/04_viral_id_nr/<pool>_vs_nr.tsv` × 29 (DIAMOND-vs-nr screen, includes `staxids`/`sscinames`/`sskingdoms`).
- `results/assemblies/<pool>_Trinity.fasta` × 29 (the Stage 03 assemblies, to pull candidate sequences from).

## Candidate-selection logic (`scripts/05a_merge_candidates.py`)

A contig is a Stage 05 candidate if **either**:
- it has a BLASTn hit against the paper's own 92/109 reference mycoviruses, **or**
- its nr hits include at least one row whose subject scientific name matches `virus` (nr itself calls the best-matching organism a virus).

I used `sscinames` (the actual organism name, e.g. "Botrytis cinerea mitovirus 6") rather than `stitle`/`sskingdoms` for the nr-side filter: `sskingdoms` turned out to be essentially unpopulated for everything in this database (a known NCBI-taxonomy quirk — "kingdom" isn't a rank virus taxonomy carries), and `stitle` risked false matches from unrelated descriptive protein names (e.g. a host "antiviral protein"). `sscinames` gave a clean signal in spot checks: host hits read like "Botrytis cinerea T4", viral hits read like "Botrytis cinerea mitovirus 3" or "Monilinia fructicola mitovirus 12."

For every candidate, the script also records whether the single **best** nr hit overall (by bitscore) is itself viral, or whether the viral signal is only a secondary, weaker hit on that contig — the latter case is flagged (`best_hit_is_viral=0`) as worth manual inspection, per CLAUDE.md Stage 04 step 3's call to watch for endogenized viral elements / chimeric host-viral contigs.

## Outputs

- `results/05_curation/<pool>_candidates.tsv` × 29 — one row per candidate contig: pool, contig id, length, paper-hit evidence (pident/evalue/stitle), nr-viral-hit evidence (pident/evalue/scientific name), the best-overall-hit's scientific name, and the ambiguity flag.
- `results/05_curation/<pool>_candidates.fasta` × 29 — the candidate contigs' actual sequences, pulled from the Trinity assemblies, ready for clustering.

## Results

| Metric | Count |
|---|---|
| **Total candidate contigs across 29 pools** | **1,992** |
| Found only via BLASTn-vs-paper-viruses | 853 |
| Found only via DIAMOND-vs-nr (not in the paper's reference set) | 174 |
| Found by **both** screens (highest confidence) | 965 |
| Ambiguous — top nr hit is non-viral but a weaker viral hit exists | 148 |

**1,992 is a much more reasonable number than either screen's raw count alone** (BLASTn alone: 1,818; nr alone: 674,708 virtually meaningless by itself) — it sits close to the paper's own pre-dereplication figure of 1,269 contigs (670 BCS, 599 BCI), which is the right ballpark: this candidate set still needs the actual dereplication/clustering step (next) to collapse Trinity isoform/fragment redundancy down toward something comparable to the paper's 158 representatives.

The **174 nr-only candidates** are the most interesting group to watch going forward — these are contigs with no hit against the paper's known 92/109 viruses but a scientific-name-confirmed viral hit in nr, i.e. candidates for viruses absent from the 2021 reference set entirely (potentially novel, or simply viruses the paper didn't happen to screen for with its narrower reference). The **148 ambiguous contigs** are the ones Stage 05's manual-inspection step should prioritize, since their strongest nr signal is host-like.

## Why this matters

This is the actual "contigs → viruses" handoff point for the rest of the pipeline. Every later stage (dereplication, abundance mapping, phylogeny, VHAMSTeR) operates only on whatever ends up in this candidate set — get it too narrow and real viruses get silently dropped before anyone looks at them again; too broad and downstream stages waste time/compute on host contamination. The dual-screen, evidence-preserving design here (rather than picking one screen or collapsing to a single hit/no-hit flag) keeps that judgment call visible and auditable instead of hidden inside a black-box filter.

## Next

Proceeding to the actual dereplication/clustering sub-step (cluster each pool's candidate contigs at 90% nt identity / 90% length using `mmseqs2 easy-cluster`, keep the longest representative per cluster) — this is lightweight compute (largest pool has 238 candidate sequences) so no new heavy-job approval is needed for it specifically.
