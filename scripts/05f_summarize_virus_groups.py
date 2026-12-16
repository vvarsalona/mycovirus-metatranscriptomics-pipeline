#!/usr/bin/env python3
"""
Stage 05f: summarize the cross-pool protein clustering (virus_groups) --
how many pools each group spans, whether it has a complete-CDS member, etc.
"""
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
CLUSTER_TSV = CURATION_DIR / "virus_groups_cluster.tsv"
ORF_SUMMARY = CURATION_DIR / "orf_summary.tsv"
OUT_TSV = CURATION_DIR / "virus_groups_summary.tsv"


def main():
    # load per-representative metadata
    meta = {}
    with open(ORF_SUMMARY) as fh:
        header = next(fh).rstrip("\n").split("\t")
        for line in fh:
            fields = line.rstrip("\n").split("\t")
            row = dict(zip(header, fields))
            meta[row["global_id"]] = row

    groups = {}  # rep_id -> list of member global_ids
    with open(CLUSTER_TSV) as fh:
        for line in fh:
            rep, member = line.rstrip("\n").split("\t")
            groups.setdefault(rep, []).append(member)

    n_multi_pool = 0
    n_with_complete = 0
    n_bcs_only = 0
    n_bci_only = 0
    n_shared = 0

    with open(OUT_TSV, "w") as fout:
        fout.write("virus_group_id\tn_members\tn_pools\tpools\trep_pool\trep_contig_id\t"
                    "rep_orf_aa_len\tany_member_complete_cds\tgeography\n")
        for rep, members in groups.items():
            pools = sorted({meta[m]["pool"] for m in members if m in meta})
            n_pools = len(pools)
            if n_pools > 1:
                n_multi_pool += 1
            any_complete = any(meta[m]["complete_cds"] == "1" for m in members if m in meta)
            if any_complete:
                n_with_complete += 1

            has_bcs = any(p.startswith("BCS") for p in pools)
            has_bci = any(p.startswith("BCI") for p in pools)
            if has_bcs and has_bci:
                geography = "shared"
                n_shared += 1
            elif has_bcs:
                geography = "spain_only"
                n_bcs_only += 1
            else:
                geography = "italy_only"
                n_bci_only += 1

            rep_meta = meta.get(rep, {})
            fout.write(f"{rep}\t{len(members)}\t{n_pools}\t{','.join(pools)}\t"
                       f"{rep_meta.get('pool','NA')}\t{rep_meta.get('contig_id','NA')}\t"
                       f"{rep_meta.get('orf_aa_len','NA')}\t{1 if any_complete else 0}\t{geography}\n")

    print(f"total_virus_groups={len(groups)} multi_pool_groups={n_multi_pool} "
          f"groups_with_a_complete_cds_member={n_with_complete} "
          f"geography: shared={n_shared} spain_only={n_bcs_only} italy_only={n_bci_only}")


if __name__ == "__main__":
    main()
