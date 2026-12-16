# Stage 05 Error & Fix: nr "virus" matches included synthetic cloning-vector names

**Date found / fixed:** 2026-12-01
**Found by:** inspecting `results/05_curated_viruses.tsv` output while implementing multi-segment pairing — one "virus group" had a 143,215-character virus_name field
**Affected step:** Stage 05a (merge Stage 04's two screens into candidates), carried forward into every downstream Stage 05 sub-step

## The symptom

While building the multi-segment pairing step, one of the 94 virus groups had a `virus_name` value that was a single 143,215-character string. Looking inside it: thousands of semicolon-separated organism names, mostly bacteria (*E. coli*, *Salmonella*, *Shigella*, etc.) and, critically, dozens of entries like `"Baculovirus expression vector pLM"`, `"Baculovirus transfer vector pBacPAK-His1"`, and `"Self-inactivating lentivirus vector pLV.C-EF1a.cyt-bGal.dCpG"`.

## Root cause

Two compounding issues in how Stage 04's nr screen's `sscinames` field (DIAMOND's "unique subject scientific name(s), separated by ';'") was interpreted in `scripts/05a_merge_candidates.py`:

1. **A single DIAMOND hit can tag thousands of organisms at once.** When a query aligns to a sequence that's identical (or near-identical) across many deposited database entries — here, apparently a very common/conserved element — DIAMOND reports *every* organism name tied to that sequence, joined by `;`, in one field. The original code applied `/virus/i` to that *entire* joined string rather than to individual names.
2. **Some of those names are synthetic lab constructs, not organisms.** Molecular biology cloning vectors are conventionally named after the virus system they're derived from (baculovirus expression systems, lentiviral transfer vectors, etc.) even though the deposited sequence is a synthetic plasmid/vector, not an infectious virus genome. `"Baculovirus expression vector pLM"` matches `/\bvirus\b/i` as plain text, but it is not a virus hit in any meaningful sense.

Together, these meant: if *any single name* among a multi-thousand-name blob happened to be a cloning-vector name containing "virus," the **entire raw blob** got treated as "nr identified this contig as viral" and stored verbatim as the `nr_viral_scientific_name` — which then became the literal grouping key in the reference-anchored virus grouping (Stage 05i), producing one garbage "virus group" (and inflating/distorting the real group count, since 48 individual candidate rows across the dataset carried this contamination, 38 of which depended on it as their *only* evidence of being viral at all).

## The fix

`scripts/05a_merge_candidates.py` now has `extract_real_virus_name()`: it splits `sscinames` on `;`, and returns the first individual name that both matches `/\bvirus\b/i` **and** does not match an exclusion pattern for vector/construct/plasmid/cloning/synthetic terms. If every virus-looking name in a hit is actually a vector/construct, the hit no longer counts as viral evidence at all. A companion `first_name()` helper also cleans up the (unrelated, purely informational) `nr_best_overall_scientific_name` field so a multi-thousand-name blob never gets written into a TSV column again, regardless of whether it happens to look viral.

## Results: before vs. after (full downstream re-run)

Fixing this upstream (Stage 05a) required re-running every step that depends on it: 05b (dereplication), 05c (ORF prediction), 05i (reference-anchored grouping), 05k (segment pairing) — all redone over the corrected candidate set.

| Metric | Before fix | After fix |
|---|---|---|
| Total candidates (Stage 05a) | 1,992 | 1,954 (−38, the false-positive-only rows) |
| nr-only candidates | 174 | 136 |
| Within-pool representatives (05b) | 1,568 | 1,532 |
| Complete-CDS representatives (05c) | 686 | 686 (unchanged — the removed rows weren't complete-CDS calls) |
| Virus groups (reference-anchored, 05i) | 94 | **91** |
| Max length of any `virus_name` value | 143,215 characters (garbage) | 67 characters (a real virus name) |

91 virus groups is, if anything, an even better match to the paper's 92 final named viruses than the pre-fix 94 was. The 12 multi-segment viruses found in Stage 05k (binarnavirus 1/2/3/5, bocivirus 1, mycovirus 3/4/5, botybirnavirus 1/2, partitivirus 3, *Botryotinia fuckeliana* partitivirus 1) were unaffected by this fix — none of their segment assignments depended on the contaminated field.

## Why this is worth remembering for later stages

Any step that treats a DIAMOND/BLAST `sscinames` or similar free-text field as a reliable species label should split on `;` first and apply exclusion filtering for non-biological entries (vectors, constructs, synthetic sequences) — not just search the raw joined string. This is exactly the kind of check CLAUDE.md's VHAMSTeR section (Stage 08) will also need when interpreting that tool's host-class calls and any text fields it reports, and the same caution applies to Stage 07's phylogeny step if reference sequences are pulled by matching text names rather than verified accessions.
