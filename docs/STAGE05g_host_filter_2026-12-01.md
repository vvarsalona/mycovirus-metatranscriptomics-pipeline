# Stage 05g (host-genome filtering) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

## What this step does and why

CLAUDE.md Stage 04 step 3 specifically calls out mapping candidates to the *B. cinerea* genome to help separate real viruses from host sequence and endogenized viral elements (EVEs — viral-derived sequence that's become a permanent part of the host genome, not an active free virus). This was the leading hypothesis for why Stage 05's virus-group count (725) was running so far above the paper's 158.

## Inputs

- `results/05_curation/virus_groups_rep_seq.fasta` (protein) → re-extracted as **nucleotide** sequences (`virus_groups_rep_nt.fasta`, 725 sequences) from `all_representatives.fasta`, since the host-genome comparison needs to be nucleotide-vs-nucleotide.
- `data/ref/bcinerea_genome/GCF_000143535.2_ASM14353v4_genomic.fna.gz` — the *B. cinerea* reference genome assembly, already downloaded in an earlier session (18 scaffolds).

## Method

- `makeblastdb` on the decompressed genome (18 sequences, built in well under a second — this is a small, mostly-complete fungal genome assembly, not a huge database).
- `blastn` of all 725 virus-group representatives against it (evalue < 1e-10, query coverage reported via `qcovs`).
- Flag a representative as **likely host sequence or an EVE** if its best genome hit is ≥95% identity **and** ≥80% query coverage — i.e., most of the contig matches the host genome almost exactly, which is what you'd expect from host transcript contamination or a viral sequence that's become permanently integrated into the genome, and not from an actively replicating free RNA/DNA virus genome segment.

## Results

| Metric | Count |
|---|---|
| Virus groups screened | 725 |
| Flagged likely host sequence / EVE | **44 (6%)** |
| Remaining after this filter | **681** |

## The honest takeaway: this filter alone does not close the gap to the paper's numbers

Going in, host contamination/EVEs were the leading hypothesis for why 725 was so much higher than the paper's 158. The result says otherwise: **only 6% of virus groups look like host sequence**, so removing them barely moves the needle (725 → 681). That means most of the gap between our candidate set and the paper's final curated list is *not* explained by undetected host contamination — it's more likely explained by one or both of:

1. **Our candidate-inclusion criteria (back in Stage 05a) are more permissive than the paper's manual curation.** Specifically, the 853 "paper_only" candidates (BLASTn hit to a known mycovirus, but the nr screen didn't independently flag them as viral) and the 174 "nr_only" candidates may include a meaningful number of weak/short/low-confidence hits that a human curator reading the alignments directly would have discarded, but our automated pipeline kept.
2. **The paper's own curation involved real human judgment calls** (Table 2/3-level manual inspection, borderline-case review) that don't reduce to any single automatable threshold — CLAUDE.md itself flags this ("manually inspect borderline ones") as something requiring human-level judgment, not purely algorithmic filtering.

I don't think blindly tightening more thresholds (e.g., requiring `complete_cds=1`, requiring both screens to agree, requiring a minimum identity on the paper-virus hit) is the right unilateral move here — each of those would mechanically shrink the count toward 158, but **shrinking a number toward a target isn't the same as correctly identifying which specific 158-ish groups are real**, and I'd rather have your judgment on which filters are actually scientifically justified versus which are just curve-fitting to the paper's figure.

## Output

- `results/05_curation/virus_groups_vs_bcinerea_genome.tsv` — raw BLASTn hits (all virus-group representatives vs. the host genome).
- `results/05_curation/virus_groups_summary_hostflagged.tsv` — the Stage 05e summary table with three new columns: best host-genome hit identity, query coverage, and the `likely_host_or_eve` flag.

## Where this leaves Stage 05

| Sub-step | Status |
|---|---|
| Merge Stage 04 screens into candidates | ✅ done (1,992) |
| Within-pool dereplication | ✅ done (1,568) |
| ORF prediction / complete-CDS flagging | ✅ done (686 complete) |
| Cross-pool grouping (>95% aa identity) | ✅ done (725 groups) |
| Host-genome / EVE filtering | ✅ done (44 flagged, 681 remain) |
| Multi-segment virus pairing (co-occurrence + termini) | ⬜ not started |
| Deciding how much further to curate the ~681 toward the paper's ~158 | ⬜ **needs your call** |
| Final `results/05_curated_viruses.tsv`/`.fasta` | ⬜ not assembled |

This feels like the right point to stop and get your read on the numbers before I either (a) apply additional automated filters that would need to be scientifically justified rather than just parameter-tuned to match the paper, (b) move on to multi-segment pairing with the current 681 as the working set and revisit curation depth later, or (c) something else you have in mind (e.g., you reviewing `virus_groups_summary_hostflagged.tsv` yourself to spot-check specific groups).
