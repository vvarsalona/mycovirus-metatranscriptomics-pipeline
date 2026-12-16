#!/usr/bin/env python3
"""
Stage 05i: re-do cross-pool virus grouping using a REFERENCE-ANCHORED key
instead of direct candidate-vs-candidate sequence clustering (which Stage
05e used and which badly over-split real viruses -- see
docs/STAGE05_regroup_fix_2026-12-01.md for the full story).

Grouping key per representative contig:
  - if it has a BLASTn hit to one of the paper's reference mycoviruses:
    the reference virus's name, normalized (strip accession, strip
    isolate/strain/pool-suffix noise) -- the reference accession acts as
    a shared genome coordinate system, so two non-overlapping fragments
    of the same virus from different pools both anchor to the same name
    even though they'd never cluster against each other directly.
  - else (nr-only candidates, no paper reference hit): the nr best-hit
    organism's scientific name, as a looser fallback anchor.

This necessarily trusts the paper's own naming to be internally
consistent for the *same* virus across different deposited accessions --
CLAUDE.md's Section 5 "known inconsistencies" notes some genuine naming
quirks in the paper (e.g. per-isolate suffixes like "-BCS17", BcAV1 vs
BcALV1 spelling variants). The normalization below handles the isolate/
pool-suffix pattern; anything else would still need manual review.
"""
import csv
import re
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATION_DIR = ROOT / "results" / "05_curation"
META_TSV = CURATION_DIR / "all_representatives_meta.tsv"
ORF_SUMMARY = CURATION_DIR / "orf_summary.tsv"
HOSTFLAG_TSV = CURATION_DIR / "all_representatives_hostflag.tsv"
OUT_GROUPS = CURATION_DIR / "virus_groups_v2.tsv"
OUT_MEMBERS = CURATION_DIR / "virus_groups_v2_members.tsv"
OUT_REP_FASTA = CURATION_DIR / "virus_groups_v2_rep_nt.fasta"
ALL_REPS_FASTA = CURATION_DIR / "all_representatives.fasta"

CUT_RE = re.compile(
    r"\b(?:isolate|strain|segment|RNA[- ]dependent RNA polymerase|"
    r"complete genome|complete cds|partial cds|polyprotein gene|"
    r"gene, complete|, complete)\b", re.IGNORECASE)
POOL_SUFFIX_RE = re.compile(r"-BC[SI]\d+\s*$")


def normalize_paper_name(stitle):
    rest = stitle.split(" ", 1)[1] if " " in stitle else stitle
    rest = CUT_RE.split(rest, maxsplit=1)[0]
    rest = rest.rstrip(",").strip()
    rest = POOL_SUFFIX_RE.sub("", rest).strip()
    return rest


def normalize_nr_name(sciname):
    return sciname.strip()


def load_candidates():
    """(pool, contig_id) -> candidate row, across all 29 pools' *_candidates.tsv"""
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

    reps = []  # list of global_id, in file order
    with open(META_TSV) as fh:
        next(fh)
        for line in fh:
            gid = line.split("\t")[0]
            reps.append(gid)

    assigned = {}  # global_id -> (key, source, pident)
    n_paper = n_nr = n_unassigned = 0
    for gid in reps:
        pool, contig_id = gid.split("__", 1)
        row = cand.get((pool, contig_id))
        if row is None:
            assigned[gid] = (f"UNASSIGNED__{gid}", "none", 0.0)
            n_unassigned += 1
            continue
        if row.get("paper_hit") == "1" and row.get("paper_stitle"):
            key = normalize_paper_name(row["paper_stitle"])
            pident = float(row["paper_pident"]) if row.get("paper_pident") else 0.0
            assigned[gid] = (key, "paper", pident)
            n_paper += 1
        elif row.get("nr_viral_hit") == "1" and row.get("nr_viral_scientific_name"):
            key = normalize_nr_name(row["nr_viral_scientific_name"])
            pident = float(row["nr_viral_pident"]) if row.get("nr_viral_pident") else 0.0
            assigned[gid] = (key, "nr", pident)
            n_nr += 1
        else:
            assigned[gid] = (f"UNASSIGNED__{gid}", "none", 0.0)
            n_unassigned += 1

    # group by key
    by_key = {}
    for gid, (key, source, pident) in assigned.items():
        by_key.setdefault(key, []).append(gid)

    def best_member(members):
        def score(gid):
            o = orf.get(gid, {})
            complete = 1 if o.get("complete_cds") == "1" else 0
            aa_len = int(o.get("orf_aa_len", 0) or 0)
            return (complete, aa_len)
        return max(members, key=score)

    rows = []
    for idx, (key, members) in enumerate(sorted(by_key.items()), start=1):
        group_id = f"VG{idx:04d}"
        rep = best_member(members)
        pools = sorted({m.split("__", 1)[0] for m in members})
        sources = sorted({assigned[m][1] for m in members})
        best_pident = max(assigned[m][2] for m in members)
        any_complete = any(orf.get(m, {}).get("complete_cds") == "1" for m in members)
        n_host_flagged = sum(1 for m in members if hostflag.get(m) == "1")
        all_host_flagged = 1 if n_host_flagged == len(members) else 0

        has_bcs = any(p.startswith("BCS") for p in pools)
        has_bci = any(p.startswith("BCI") for p in pools)
        geography = "shared" if (has_bcs and has_bci) else ("spain_only" if has_bcs else "italy_only")

        rows.append({
            "virus_group_id": group_id,
            "virus_name": key,
            "n_members": len(members),
            "n_pools": len(pools),
            "pools": ",".join(pools),
            "evidence_source": "+".join(sources),
            "best_pident": f"{best_pident:.2f}",
            "rep_global_id": rep,
            "rep_pool": rep.split("__", 1)[0],
            "rep_contig_id": rep.split("__", 1)[1],
            "any_member_complete_cds": 1 if any_complete else 0,
            "n_members_flagged_host_or_eve": n_host_flagged,
            "all_members_flagged_host_or_eve": all_host_flagged,
            "geography": geography,
        })

    fieldnames = ["virus_group_id","virus_name","n_members","n_pools","pools",
                  "evidence_source","best_pident","rep_global_id","rep_pool",
                  "rep_contig_id","any_member_complete_cds",
                  "n_members_flagged_host_or_eve","all_members_flagged_host_or_eve","geography"]
    with open(OUT_GROUPS, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, delimiter="\t")
        w.writeheader()
        for row in rows:
            w.writerow(row)

    with open(OUT_MEMBERS, "w") as fh:
        fh.write("virus_group_id\tglobal_id\tpool\tcontig_id\n")
        for row in rows:
            key = row["virus_name"]
            for m in by_key[key]:
                pool, contig_id = m.split("__", 1)
                fh.write(f"{row['virus_group_id']}\t{m}\t{pool}\t{contig_id}\n")

    wanted_reps = {row["rep_global_id"] for row in rows}
    n_written = 0
    with open(ALL_REPS_FASTA) as fin, open(OUT_REP_FASTA, "w") as fout:
        write_this = False
        for line in fin:
            if line.startswith(">"):
                name = line[1:].strip().split()[0]
                write_this = name in wanted_reps
                if write_this:
                    n_written += 1
            if write_this:
                fout.write(line)

    n_total_groups = len(rows)
    n_multi_member = sum(1 for r in rows if r["n_members"] > 1)
    n_multi_pool = sum(1 for r in rows if int(r["n_pools"]) > 1)
    n_with_complete = sum(1 for r in rows if r["any_member_complete_cds"] == 1)
    n_all_host = sum(1 for r in rows if r["all_members_flagged_host_or_eve"] == 1)
    n_shared = sum(1 for r in rows if r["geography"] == "shared")
    n_spain = sum(1 for r in rows if r["geography"] == "spain_only")
    n_italy = sum(1 for r in rows if r["geography"] == "italy_only")

    print(f"representatives_in={len(reps)} (paper_anchored={n_paper} nr_anchored={n_nr} unassigned={n_unassigned})")
    print(f"virus_groups_out={n_total_groups}")
    print(f"groups_with_multiple_members={n_multi_member}")
    print(f"groups_spanning_multiple_pools={n_multi_pool}")
    print(f"groups_with_a_complete_cds_member={n_with_complete}")
    print(f"groups_where_ALL_members_flagged_host_or_eve={n_all_host}")
    print(f"geography: shared={n_shared} spain_only={n_spain} italy_only={n_italy}")
    print(f"rep_fasta_written={n_written}")


if __name__ == "__main__":
    main()
