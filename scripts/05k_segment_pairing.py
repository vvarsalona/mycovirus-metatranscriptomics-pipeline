#!/usr/bin/env python3
"""
Stage 05k: multi-segment virus pairing + final curated-virus table.

Stage 05i's reference-anchored grouping (virus_groups_v2) already merges
different genome segments of the same multi-segment virus into one group,
as a side effect of its name normalization stripping "segment N"/"segment
RNAn" descriptors out of the paper's reference titles -- e.g. "Botrytis
cinerea mycovirus 4 isolate ... segment RNA2, complete sequence" and
"... segment RNA4, complete sequence" both normalize to "Botrytis cinerea
mycovirus 4". Verified against the reference FASTA: 11 virus names in our
paper-reference set carry an explicit "segment" descriptor (binarnavirus
1/2/3/5, bocivirus 1, botybirnavirus 1/2, mycovirus 3/4/5, partitivirus 3),
matching CLAUDE.md's bisegmented/trisegmented/tetrasegmented test cases.

This step makes that structure explicit rather than leaving segments
undifferentiated within a group: it re-extracts the ORIGINAL (un-
normalized) segment descriptor for each paper-anchored member, and
produces one row per (virus_id, segment) -- the schema CLAUDE.md's
Stage 05 asks for (results/05_curated_viruses.tsv/.fasta: virus_id,
segment, pool, genome_type).

Caveat: segment info is only extracted for paper-anchored members (the
174 nr-anchored candidates don't have a comparably curated segment label
available and are assigned segment="U" / unsegmented by default -- in
practice this is unlikely to matter since multi-segment viruses in this
dataset are all well-characterized, previously-deposited references the
paper itself already has, not novel nr-only discoveries).

genome_type is a best-effort KEYWORD-BASED heuristic derived from each
virus's family-indicating name component (e.g. "mitovirus" -> ssRNA(+),
"partitivirus"/"botybirnavirus" -> dsRNA, "negative stranded"/"NSRV"/
"bunya-like" -> ssRNA(-), "ssDNA" -> ssDNA). This is NOT an independent
verification -- it is read directly off of the paper's own naming
convention for its reference viruses, so it inherits any errors in the
reference headers; document rather than present as independently derived.
"""
import csv
import re
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
GROUPS_TSV = CURATION_DIR / "virus_groups_v2.tsv"
MEMBERS_TSV = CURATION_DIR / "virus_groups_v2_members.tsv"
ORF_SUMMARY = CURATION_DIR / "orf_summary.tsv"
HOSTFLAG_TSV = CURATION_DIR / "all_representatives_hostflag.tsv"
ALL_REPS_FASTA = CURATION_DIR / "all_representatives.fasta"

OUT_TSV = ROOT / "results" / "05_curated_viruses.tsv"
OUT_FASTA = ROOT / "results" / "05_curated_viruses.fasta"

SEGMENT_RE = re.compile(r"\bsegment\s+([A-Za-z0-9]+)\b", re.IGNORECASE)

GENOME_TYPE_RULES = [
    (re.compile(r"ssDNA", re.IGNORECASE), "ssDNA"),
    (re.compile(r"negative[- ]stranded|negative stranded RNA|NSRV|bunya-like|orthobunya-like", re.IGNORECASE), "ssRNA(-)"),
    (re.compile(r"partitivirus|botybirnavirus|quadrivirus|victorivirus", re.IGNORECASE), "dsRNA"),
    (re.compile(r"endornavirus", re.IGNORECASE), "dsRNA(-like)"),
    (re.compile(r"mitovirus|narnavirus|binarnavirus|ourmia-like|umbra-like|fusarivirus|"
                r"hypovirus|deltaflexivirus|mycoflexivirus|flexivirus|alpha-like|tymo-like|"
                r"bocivirus", re.IGNORECASE), "ssRNA(+)"),
]


def guess_genome_type(virus_name):
    for pattern, gtype in GENOME_TYPE_RULES:
        if pattern.search(virus_name):
            return gtype
    return "unknown"


def load_candidates():
    cand = {}
    for f in CURATION_DIR.glob("*_candidates.tsv"):
        with open(f) as fh:
            r = csv.DictReader(fh, delimiter="\t")
            for row in r:
                cand[(row["pool"], row["contig_id"])] = row
    return cand


def load_orf_summary():
    meta = {}
    with open(ORF_SUMMARY) as fh:
        r = csv.DictReader(fh, delimiter="\t")
        for row in r:
            meta[row["global_id"]] = row
    return meta


def load_hostflag():
    flag = {}
    with open(HOSTFLAG_TSV) as fh:
        r = csv.DictReader(fh, delimiter="\t")
        for row in r:
            flag[row["global_id"]] = row["likely_host_or_eve"]
    return flag


def main():
    cand = load_candidates()
    orf = load_orf_summary()
    hostflag = load_hostflag()

    groups = {}
    with open(GROUPS_TSV) as fh:
        r = csv.DictReader(fh, delimiter="\t")
        for row in r:
            groups[row["virus_group_id"]] = row

    members_by_group = {}
    with open(MEMBERS_TSV) as fh:
        r = csv.DictReader(fh, delimiter="\t")
        for row in r:
            members_by_group.setdefault(row["virus_group_id"], []).append(row)

    # assign segment label to every member
    member_segment = {}
    n_segmented_members = 0
    for gid, members in members_by_group.items():
        for m in members:
            global_id = m["global_id"]
            pool, contig_id = m["pool"], m["contig_id"]
            row = cand.get((pool, contig_id), {})
            seg = "U"
            if row.get("paper_hit") == "1" and row.get("paper_stitle"):
                mobj = SEGMENT_RE.search(row["paper_stitle"])
                if mobj:
                    seg = mobj.group(1).upper()
                    n_segmented_members += 1
            member_segment[global_id] = seg

    def score(global_id):
        o = orf.get(global_id, {})
        complete = 1 if o.get("complete_cds") == "1" else 0
        aa_len = int(o.get("orf_aa_len", 0) or 0)
        return (complete, aa_len)

    out_rows = []
    n_multi_segment_viruses = 0
    for gid, group in sorted(groups.items()):
        members = members_by_group.get(gid, [])
        by_segment = {}
        for m in members:
            seg = member_segment[m["global_id"]]
            by_segment.setdefault(seg, []).append(m)

        distinct_segments = [s for s in by_segment if s != "U"]
        if len(distinct_segments) > 1:
            n_multi_segment_viruses += 1

        gtype = guess_genome_type(group["virus_name"])

        for seg, seg_members in sorted(by_segment.items()):
            seg_global_ids = [m["global_id"] for m in seg_members]
            rep = max(seg_global_ids, key=score)
            rep_pool, rep_contig = rep.split("__", 1)
            pools = sorted({m["pool"] for m in seg_members})
            any_complete = any(orf.get(g, {}).get("complete_cds") == "1" for g in seg_global_ids)
            n_host = sum(1 for g in seg_global_ids if hostflag.get(g) == "1")

            out_rows.append({
                "virus_id": gid,
                "virus_name": group["virus_name"],
                "segment": seg,
                "genome_type": gtype,
                "n_members": len(seg_members),
                "n_pools": len(pools),
                "pools": ",".join(pools),
                "rep_global_id": rep,
                "rep_pool": rep_pool,
                "rep_contig_id": rep_contig,
                "rep_complete_cds": orf.get(rep, {}).get("complete_cds", "0"),
                "any_member_complete_cds": 1 if any_complete else 0,
                "n_members_flagged_host_or_eve": n_host,
                "geography": group["geography"],
            })

    fieldnames = ["virus_id","virus_name","segment","genome_type","n_members","n_pools","pools",
                  "rep_global_id","rep_pool","rep_contig_id","rep_complete_cds",
                  "any_member_complete_cds","n_members_flagged_host_or_eve","geography"]
    with open(OUT_TSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, delimiter="\t")
        w.writeheader()
        for row in out_rows:
            w.writerow(row)

    wanted = {row["rep_global_id"] for row in out_rows}
    n_written = 0
    with open(ALL_REPS_FASTA) as fin, open(OUT_FASTA, "w") as fout:
        write_this = False
        for line in fin:
            if line.startswith(">"):
                name = line[1:].strip().split()[0]
                write_this = name in wanted
                if write_this:
                    n_written += 1
            if write_this:
                fout.write(line)

    n_segment_rows = len(out_rows)
    n_unknown_type = sum(1 for r in out_rows if r["genome_type"] == "unknown")
    print(f"virus_ids={len(groups)} multi_segment_viruses={n_multi_segment_viruses} "
          f"total_virus_id_segment_rows={n_segment_rows} segmented_members_found={n_segmented_members}")
    print(f"genome_type unresolved (unknown)={n_unknown_type} of {n_segment_rows}")
    print(f"representative_fasta_sequences_written={n_written}")


if __name__ == "__main__":
    main()
