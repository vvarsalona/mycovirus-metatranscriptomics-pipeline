#!/usr/bin/env python3
"""
Stage 09a: merge Stage 05-08 into results/master_table.tsv, one row per
virus_id+segment: pool(s), genome type, taxonomy/clade, reads, wet-lab
validated?, VHAMSTeR host call + confidence.
"""
import csv
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
OUT = ROOT / "results" / "master_table.tsv"

# Table 2 of Ruiz-Padilla et al. 2021 (p.31): per-virus RT-qPCR validation
# fraction (samples positive / samples tested). Keyed by (virus_name,
# segment) when Table 2 specifies a segment; keyed by (virus_name, None)
# when Table 2 reports only one combined row for a multi-segment virus
# (binarnavirus 1 and 5 -- ambiguous which segment was tested; flagged,
# not guessed, in the "validation_note" column).
TABLE2_VALIDATION = {
    ("Botrytis cinerea mycovirus 3", "RNA1"): "4/4",
    ("Botrytis cinerea mycovirus 3", "RNA2"): "4/4",
    ("Botrytis cinerea botybirnavirus 2", "RNA1"): "1/1",
    ("Botrytis cinerea botybirnavirus 2", "RNA2"): "1/1",
    ("Botrytis porri botybirnavirus 1", "RNA1"): "1/1",
    ("Botrytis porri botybirnavirus 1", "RNA2"): "1/1",
    ("Botrytis cinerea mycovirus 5", "RNA1"): "5/5",
    ("Botrytis cinerea mycovirus 5", "RNA2"): "5/5",
    ("Botryotinia fuckeliana partitivirus 1", "RNA1"): "4/4",
    ("Botryotinia fuckeliana partitivirus 1", "RNA2"): "4/4",
    ("Botrytis cinerea mycovirus 4", "RNA1"): "6/6",
    ("Botrytis cinerea mycovirus 4", "RNA2"): "6/6",
    ("Botrytis cinerea mycovirus 4", "RNA3"): "6/6",
    ("Botrytis cinerea mycovirus 4", "RNA4"): "6/6",
    ("Botrytis cinerea victorivirus 2", None): "2/2 (BCS9) + 4/4 (BCS14)",
    ("Botrytis cinerea victorivirus 3", None): "2/2",
    ("Botrytis cinerea alpha-like virus 1", "U"): "20/20",
    ("Botrytis cinerea flexivirus 1", "U"): "3/3",
    ("Botrytis cinerea deltaflexivirus 1", "U"): "1/1",
    ("Botrytis cinerea umbra-like virus 1", "U"): "3/3",
    ("Botrytis cinerea endornavirus 2", "U"): "4/4",
    ("Botrytis cinerea endornavirus 3", "U"): "4/4",
    ("Botrytis cinerea fusarivirus 3", "U"): "1/1",
    ("Botrytis cinerea fusarivirus 5", "U"): "5/5",
    ("Botrytis cinerea fusarivirus 7", "U"): "8/8",
    ("Botrytis cinerea hypovirus 2", "U"): "2/2",
    ("Botrytis cinerea hypovirus 3", "U"): "11/11",
    ("Botrytis cinerea hypovirus 4", "U"): "14/21",
    ("Botrytis cinerea binarnavirus 1", None): "2/2 (segment not specified in Table 2)",
    ("Botrytis cinerea binarnavirus 2", "1"): "1/1 (Table 2: RdRp segment)",
    ("Botrytis cinerea binarnavirus 2", "2"): "1/1 (Table 2: HP segment)",
    ("Botrytis cinerea narnavirus 4", "U"): "3/4",
    ("Botrytis cinerea binarnavirus 5", None): "11/11 (segment not specified in Table 2)",
    ("Botrytis cinerea ourmia-like virus 9", "U"): "7/7",
    ("Botrytis cinerea ourmia-like virus 11", "U"): "11/12",
    ("Botrytis cinerea ourmia-like virus 16", "U"): "23/23",
    ("Sclerotinia sclerotiorum mitovirus 4", "U"): "20/20",
    ("Botrytis cinerea mitovirus 6", "U"): "8/8",
    ("Botrytis cinerea mitovirus 5", "U"): "22/22",
    ("Botrytis cinerea mitovirus 9", "U"): "29/29",
    ("Botrytis cinerea bocivirus 1", "1"): "1/1",
    ("Botrytis cinerea bocivirus 1", "2"): "1/1",
    ("Botrytis cinerea bocivirus 1", "3"): "1/1",
    ("Botrytis cinerea orthobunya-like virus 1", "U"): "13/13",
    ("Botrytis cinerea negative-stranded RNA virus 3", "U"): "4/4",
    ("Botrytis cinerea negative-stranded RNA virus 6", "U"): "1/1",
    ("Botrytis cinerea ssDNA virus 1", "U"): "9/9",
}


def read_tsv(path, delim="\t"):
    with open(path) as fh:
        return list(csv.DictReader(fh, delimiter=delim))


def main():
    curated = read_tsv(ROOT / "results" / "05_curated_viruses.tsv")
    presence = {r["virus_id"]: r for r in read_tsv(ROOT / "results" / "06_abundance" / "presence_absence.tsv")}
    clade_by_virus = {r["virus_id"]: r["clade"] for r in read_tsv(ROOT / "results" / "07_phylogeny" / "our_rdrp_meta.tsv")}
    vh_by_header = {r["header"]: r for r in read_tsv(ROOT / "results" / "08_vhamster_calls.tsv") if r["dataset"] == "ours"}

    # reads per virus+segment: read_counts_per_reference.tsv has rep_global_id/virus_id/segment + per-pool counts
    ref_reads = read_tsv(ROOT / "results" / "06_abundance" / "read_counts_per_reference.tsv")
    pool_cols = None
    reads_by_virus_segment = {}
    for row in ref_reads:
        if pool_cols is None:
            pool_cols = [k for k in row.keys() if k not in ("rep_global_id", "virus_id", "virus_name", "segment")]
        total = sum(int(row[p]) for p in pool_cols)
        reads_by_virus_segment[(row["virus_id"], row["segment"])] = total

    out_rows = []
    for row in curated:
        vid = row["virus_id"]
        vname = row["virus_name"]
        seg = row["segment"]
        header = f"{vid}|{seg}|{row['rep_pool']}"
        vh = vh_by_header.get(header, {})
        pres = presence.get(vid, {})

        validation = TABLE2_VALIDATION.get((vname, seg))
        validation_note = ""
        if validation is None:
            validation = TABLE2_VALIDATION.get((vname, None))
            if validation:
                validation_note = "matched at virus-level only; Table 2 did not break this entry down by segment"
        if validation is None:
            validation = "not in Table 2"

        out_rows.append({
            "virus_id": vid,
            "virus_name": vname,
            "segment": seg,
            "genome_type": row["genome_type"],
            "clade": clade_by_virus.get(vid, ""),
            "n_pools": row["n_pools"],
            "pools": row["pools"],
            "geography": row["geography"],
            "total_reads_all_pools": reads_by_virus_segment.get((vid, seg), ""),
            "n_pools_present_gt500reads": pres.get("n_pools_present", ""),
            "complete_cds": row["rep_complete_cds"],
            "table2_validated": validation,
            "table2_validation_note": validation_note,
            "vhamster_predicted_domain": vh.get("predicted_domain", ""),
            "vhamster_domain_confidence": vh.get("domain_confidence", ""),
            "vhamster_predicted_host": vh.get("predicted_host", ""),
            "vhamster_host_confidence": vh.get("host_confidence", ""),
        })

    fields = list(out_rows[0].keys())
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        w.writeheader()
        w.writerows(out_rows)

    n_validated = sum(1 for r in out_rows if r["table2_validated"] != "not in Table 2")
    print(f"wrote {len(out_rows)} rows to {OUT}")
    print(f"  {n_validated} rows have a Table 2 wet-lab validation match")


if __name__ == "__main__":
    main()
