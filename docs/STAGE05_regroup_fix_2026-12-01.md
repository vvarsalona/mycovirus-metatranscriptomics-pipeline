# Stage 05 Error & Fix: cross-pool virus grouping was badly over-splitting real viruses

**Date found / fixed:** 2026-12-01
**Found by:** user inspection (noticed "Sclerotinia sclerotiorum mitovirus 3" repeated across multiple rows in the per-pool `.tsv` files)
**Affected step:** Stage 05e (cross-pool protein clustering), originally reported in `docs/STAGE05e_crosspool_cluster_2026-12-01.md`

## The symptom

Stage 05e clustered all 1,568 within-pool representatives' ORF protein sequences against each other (mmseqs2, `--min-seq-id 0.95 -c 0.8 --cov-mode 0 --cluster-mode 2`) and produced 725 "virus groups" — far above the paper's final 158/109/92. Host-genome filtering (Stage 05g) only explained 6% of that gap (44/725), which was already a sign something else was wrong. The user then asked directly whether named viruses were being repeated across multiple rows, which prompted a direct check.

## Root cause

**Quantified:** among the 725 groups, 78 distinct named viruses appeared as a best reference hit. **59 of those 78 names (76%) were split across more than one virus_group, and 596 of the 725 groups (82%) were involved in one of these splits.** The worst cases were extreme — e.g. "Botrytis cinerea negative stranded RNA virus 9" alone was split into **53 separate groups**; "Botrytis cinerea hypovirus 3" into 48; several others into 30+.

The mechanism: mmseqs2 clustering can only merge two sequences that actually **align to each other**. Trinity assembles each pool independently, and viral genome coverage/completeness varies a lot pool to pool — so pool A's contig might cover the 5′ third of a virus's genome, pool B's contig the 3′ third of the *same* virus, and the two contigs share essentially no sequence overlap with **each other**, even though both independently match the **same reference virus** at high identity over their own aligned region. Direct candidate-vs-candidate clustering correctly reports those two contigs as dissimilar (they genuinely don't align) and keeps them in separate groups — it has no way to know they're fragments of the same underlying genome unless something else ties them together.

## The fix

Replaced candidate-vs-candidate clustering with **reference-anchored grouping**: instead of clustering contigs against each other, group them by **which reference virus they each best match** (`scripts/05i_reference_anchored_groups.py`). The reference accession/name acts as a shared coordinate system, so two non-overlapping fragments of the same virus from different pools both anchor to the same group even though they'd never cluster against each other directly.

Concretely, for each of the 1,568 within-pool representatives:
- If it has a BLASTn hit to one of the paper's 92/109 reference mycoviruses: group key = that reference's name, **normalized** to strip the accession number, isolate/strain descriptors, trailing gene/CDS descriptions, and a pool-specific suffix pattern (e.g. "-BCS17") that CLAUDE.md's own Section 5 notes the paper's deposited names sometimes carry (e.g. "Botrytis cinerea victorivirus 3-BCS17").
- Else (the 174 "nr-only" candidates with no paper reference hit): group key = the nr best-hit organism's scientific name, as a looser fallback anchor (nr names don't carry the same isolate-suffix noise, so less normalization needed, but they're also a less curated label than the paper's own reference set).
- The host/EVE BLASTn screen (Stage 05g) was also extended from the old 725 cluster-representatives to **all 1,568** representatives, so every member of every new group has an individual host-flag (not just one representative per old, incorrect group).

## Results: before vs. after

| Metric | Before (Stage 05e, candidate clustering) | After (Stage 05i, reference-anchored) | Paper |
|---|---|---|---|
| Virus groups | 725 | **94** | 92 (final named) / 158 (post-dereplication) |
| Groups with a complete-CDS member | 429 | 73 | 109 |
| Groups spanning >1 pool | 221 | 65 | — |
| Geography: shared (Spain+Italy) | 94 | 41 | 55 |
| Geography: Spain-only | 449 | 40 | 32 |
| Geography: Italy-only | 182 | 13 | 5 |
| Groups where ALL members are host/EVE-flagged | — (44 individual reps flagged) | **0** | — |

**94 virus groups lines up remarkably well with the paper's 92 final named viruses** — this is the strongest sanity-check result in the pipeline so far. The geography split (41 shared / 40 Spain-only / 13 Italy-only) is directionally similar to the paper's (55/32/5: shared and Spain-only both the larger categories, Italy-only smallest) without being an exact match, which is expected given database/tool drift. No group is now *entirely* composed of host/EVE-flagged members, consistent with the earlier finding that host contamination was never the main driver of the inflated count — it was the clustering methodology.

## Caveats / what this fix does NOT resolve

1. **Name normalization is a heuristic**, documented in the script's own docstring: it strips common patterns (isolate/strain/segment descriptors, a `-BC[SI]\d+` pool suffix) but CLAUDE.md's Section 5 flags other known naming inconsistencies in the paper itself (e.g. "BcAV1 vs BcALV1" spelling variants, "BcBV1 sometimes typed 'BcBYV1'") that this normalization would **not** catch — those would still show up as separate groups if they occur in this dataset's hits, and would need manual review to confirm whether that's correct or another case of the same underlying issue.
2. **The 174 nr-anchored candidates group by nr's organism name**, which is a different (and less curated) naming source than the paper's reference set — these groups deserve more scrutiny than the paper-anchored ones before being treated with equal confidence.
3. **This only fixes grouping of the SAME virus's fragments.** It does not do multi-segment virus pairing (recognizing that two groups with *different* names are actually two segments of one multi-segment virus, like the paper's bisegmented BcBNV1/2/3/5) — that's still a separate, not-yet-started piece of Stage 05 work, and arguably easier now that groups are no longer artificially fragmented.
4. Host/EVE flagging remains per-individual-contig; a group's "all members flagged" status is reported but groups with *some* (not all) flagged members haven't been individually reviewed.

## Files

- `scripts/05i_reference_anchored_groups.py` — the fix itself.
- `scripts/05j_flag_host_all_reps.py` — host/EVE screen extended to all 1,568 reps.
- `results/05_curation/virus_groups_v2.tsv` — the corrected group table (94 rows: name, member/pool counts, evidence source, representative, complete-CDS flag, host-flag counts, geography).
- `results/05_curation/virus_groups_v2_members.tsv` — group → member adjacency list.
- `results/05_curation/virus_groups_v2_rep_nt.fasta` — one representative nucleotide sequence per group (94 sequences).
- `results/05_curation/all_representatives_vs_bcinerea_genome.tsv`, `all_representatives_hostflag.tsv` — the extended (all-1,568) host/EVE screen.
- The old, superseded Stage 05e outputs (`virus_groups_cluster.tsv`, `virus_groups_summary*.tsv`, etc.) are left in place for reference/comparison, not deleted.
