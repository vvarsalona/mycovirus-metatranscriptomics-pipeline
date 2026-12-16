# Stage 05k (multi-segment pairing + final curated viruses) — Completion Report

**Date:** 2026-12-01
**Project root:** `/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics`

This step produces CLAUDE.md's actual named Stage 05 deliverables: `results/05_curated_viruses.tsv` and `results/05_curated_viruses.fasta`, with the `virus_id, segment, pool, genome_type` column set it asks for. It builds on `results/05_curation/virus_groups_v2.tsv` (91 virus groups, re-run after the nr-name fix — see `docs/STAGE05_nr_virus_name_fix_2026-12-01.md`).

## Why this step exists

Stage 05i's reference-anchored grouping fixed the over-splitting problem (one virus, many groups) by anchoring on normalized reference-virus names — but that normalization deliberately strips "segment N"/"segment RNAn" text out of the paper's deposited titles, which means it also silently *merges* every segment of a multi-segment virus into one undifferentiated group. That's the right behavior for "is this the same virus" but wrong for the final table: CLAUDE.md wants one row per virus **segment**, not one row per virus, so multi-segment viruses need their segment structure put back explicitly rather than left flattened.

## Method

For each paper-anchored representative (1,420 of the 1,532 total), re-extract the **original, un-normalized** segment descriptor from its reference hit's title via `segment\s+([A-Za-z0-9]+)` (e.g. "segment 2" → `2`, "segment RNA3" → `RNA3`). Representatives without a segment descriptor (the vast majority — true single-segment viruses) get `segment = "U"`. The 112 nr-anchored representatives (no paper-reference hit) are also assigned `"U"` by default — there's no comparably curated segment label available from nr, though in practice this is unlikely to matter since every known multi-segment virus in this dataset is one the paper itself already characterized and deposited with segment labels.

Within each of the 91 virus groups, members are then split by this segment label, and one representative (longest / most-complete ORF) is picked **per segment** rather than one per whole virus.

A best-effort `genome_type` tag was also added, derived by keyword-matching each virus's family-indicating name component against the genome-type categories CLAUDE.md's Section 5 table uses (e.g. "mitovirus"/"narnavirus"/"hypovirus" → ssRNA(+); "partitivirus"/"botybirnavirus" → dsRNA; "negative stranded"/"NSRV"/"bunya-like" → ssRNA(-); "ssDNA" → ssDNA). **This is read directly off the paper's own naming convention, not independently derived** — it will correctly tag anything using the paper's Botrytis-specific family-suffix naming, and will (correctly) come back `unknown` for generic names like "mycovirus 3/4/5" or non-Botrytis nr-discovered names that don't follow that convention.

## Validation: the three CLAUDE.md "key test case" multi-segment viruses, found correctly

| Virus | Paper's description | Segments found |
|---|---|---|
| Binarnavirus 1 | bisegmented | 2 (segment 1, segment 2) |
| Binarnavirus 2 | bisegmented | 2 |
| Binarnavirus 3 | bisegmented | 2 |
| Binarnavirus 5 | bisegmented | 2 |
| Bocivirus 1 | trisegmented | 3 (segment 1, 2, 3) |
| Mycovirus 4 (BcMyV4) | tetrasegmented | 4 (RNA1, RNA2, RNA3, RNA4) |

All six matched CLAUDE.md's explicit expectations exactly. Six more multi-segment viruses were found beyond CLAUDE.md's named test cases (the reference set has 12 segmented virus names total, confirmed by grepping the reference FASTA directly): botybirnavirus 1 and 2, mycovirus 3 and 5, partitivirus 3, and *Botryotinia fuckeliana* partitivirus 1 — all bisegmented, consistent with the paper's Section 5 breakdown ("2 botybirnaviruses... 2 partitiviruses").

## Outputs

- **`results/05_curated_viruses.tsv`** — 106 rows (one per virus_id+segment): `virus_id, virus_name, segment, genome_type, n_members, n_pools, pools, rep_global_id, rep_pool, rep_contig_id, rep_complete_cds, any_member_complete_cds, n_members_flagged_host_or_eve, geography`.
- **`results/05_curated_viruses.fasta`** — 106 representative nucleotide sequences, one per row above.

## Results

| Metric | Count | Paper (for context) |
|---|---|---|
| Distinct virus_ids (named viruses/groups) | 91 | 92 final named |
| Multi-segment viruses | 12 | explicitly flags 3 as key test cases; paper's full breakdown implies ~6 bisegmented + others |
| Total virus_id+segment rows | **106** | 109 with complete CDS |
| Rows with a complete-CDS member | 83 | 109 |
| genome_type resolved (keyword match) | 87 of 106 | — |
| genome_type unresolved ("unknown") | 19 of 106 | — |

The 19 "unknown" genome_type entries are a mix of generically-named paper viruses ("mycovirus 3/4/5" — the paper itself likely classifies these more specifically elsewhere, just not recoverable from the name alone) and several **nr-anchored candidates not in the paper's own reference set at all** — e.g. "Cucumber mosaic virus (strain Trk7)", "finch CRESS-DNA virus", "Heterobasidion narna-like virus 1", "Plasmopara viticola lesion associated mycobunyavirales-like virus 4", "Sclerotinia sclerotiorum mycoalphavirus virus 1". These are exactly the kind of "novel, absent from the 2021 reference set" candidates the nr screen was meant to surface back in Stage 04 — worth flagging to you specifically, since some (the finch virus, the cucumber mosaic virus) look like they could plausibly be spurious/contaminant hits rather than genuine Botrytis mycoviruses, and would benefit from a closer look before being treated as real discoveries.

## Where this leaves Stage 05

| Sub-step | Status |
|---|---|
| Merge Stage 04 screens into candidates | ✅ done (1,954, after the nr-name fix) |
| Within-pool dereplication | ✅ done (1,532) |
| ORF prediction / complete-CDS flagging | ✅ done (686 complete) |
| Cross-pool grouping (reference-anchored) | ✅ done (91 virus groups) |
| Host-genome / EVE filtering | ✅ done (122/1,532 individual contigs flagged; no group is 100% host/EVE) |
| Multi-segment virus pairing | ✅ done (12 multi-segment viruses, 106 total virus_id+segment rows) |
| Final `results/05_curated_viruses.tsv`/`.fasta` | ✅ **assembled — Stage 05's named deliverables now exist** |

This is the first point where Stage 05's CLAUDE.md-specified output files actually exist. A few things worth your attention before treating this as fully final: the handful of unusual-looking nr-anchored "unknown" genome-type candidates flagged above, and the fact that genome_type is a naming-convention heuristic rather than an independently derived classification.
