#!/usr/bin/env python3
"""
Stage 06c: aggregate per-pool bwa idxstats into reference x pool and
virus x pool read-count matrices, apply the paper's >500-read presence
threshold, and compute the geography summary (shared / Spain-only /
Italy-only) for comparison against Section 5's 55/32/5 split.

Inputs:
  results/05_curated_viruses.tsv          -- rep_global_id -> virus_id/segment/geography map
  results/06_abundance/idxstats/*.idxstats.tsv  -- one per pool, from `samtools idxstats`
  config/pools.tsv                        -- pool -> region (Spain/Italy)

Outputs (results/06_abundance/):
  read_counts_per_reference.tsv  -- one row per curated-set sequence, one column per pool
  read_counts_per_virus.tsv      -- summed across a virus's segments, one column per pool
  presence_absence.tsv           -- binary (>500 mapped reads) per virus per pool
  geography_summary.tsv          -- per-virus call: Spain-only / Italy-only / shared, vs paper
"""
import csv
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
CURATED_TSV = ROOT / "results" / "05_curated_viruses.tsv"
IDXSTATS_DIR = ROOT / "results" / "06_abundance" / "idxstats"
POOLS_TSV = ROOT / "config" / "pools.tsv"
OUT_DIR = ROOT / "results" / "06_abundance"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PRESENCE_THRESHOLD = 500


def load_pool_region():
    region = {}
    with open(POOLS_TSV) as fh:
        header = fh.readline()
        for line in fh:
            f = line.rstrip("\n").split("\t")
            region[f[3]] = f[4]  # pool -> region (Spain/Italy)
    return region


def load_curated():
    """rep_global_id -> (virus_id, virus_name, segment, geography)"""
    rows = []
    ref_map = {}
    with open(CURATED_TSV) as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            rows.append(row)
            ref_map[row["rep_global_id"]] = row
    return rows, ref_map


def load_pools():
    with open(POOLS_TSV) as fh:
        next(fh)
        return [line.rstrip("\n").split("\t")[3] for line in fh]


def load_idxstats(pool):
    path = IDXSTATS_DIR / f"{pool}.idxstats.tsv"
    counts = {}
    with open(path) as fh:
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if f[0] == "*":
                continue
            ref, length, mapped, unmapped = f
            counts[ref] = int(mapped)
    return counts


def main():
    region = load_pool_region()
    curated_rows, ref_map = load_curated()
    pools = load_pools()

    # reference x pool matrix
    ref_pool_counts = {ref: {} for ref in ref_map}
    missing_idxstats = []
    for pool in pools:
        path = IDXSTATS_DIR / f"{pool}.idxstats.tsv"
        if not path.exists():
            missing_idxstats.append(pool)
            continue
        counts = load_idxstats(pool)
        for ref in ref_map:
            ref_pool_counts[ref][pool] = counts.get(ref, 0)

    if missing_idxstats:
        print(f"WARNING: missing idxstats for pools: {missing_idxstats}", flush=True)

    with open(OUT_DIR / "read_counts_per_reference.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["rep_global_id", "virus_id", "virus_name", "segment"] + pools)
        for ref in sorted(ref_pool_counts):
            row = ref_map[ref]
            w.writerow([ref, row["virus_id"], row["virus_name"], row["segment"]]
                        + [ref_pool_counts[ref].get(p, 0) for p in pools])

    # virus_id x pool matrix (sum across all of that virus's segment representatives)
    virus_names = {}
    virus_pool_counts = {}
    for ref, row in ref_map.items():
        vid = row["virus_id"]
        virus_names[vid] = row["virus_name"]
        virus_pool_counts.setdefault(vid, {p: 0 for p in pools})
        for p in pools:
            virus_pool_counts[vid][p] += ref_pool_counts[ref].get(p, 0)

    with open(OUT_DIR / "read_counts_per_virus.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["virus_id", "virus_name"] + pools)
        for vid in sorted(virus_pool_counts):
            w.writerow([vid, virus_names[vid]] + [virus_pool_counts[vid][p] for p in pools])

    # presence/absence (>500 mapped reads) + geography call
    geo_rows = []
    with open(OUT_DIR / "presence_absence.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["virus_id", "virus_name"] + pools + ["n_pools_present", "geography_observed"])
        for vid in sorted(virus_pool_counts):
            present = {p: (1 if virus_pool_counts[vid][p] > PRESENCE_THRESHOLD else 0) for p in pools}
            n_present = sum(present.values())
            spain_present = any(present[p] and region.get(p) == "Spain" for p in pools)
            italy_present = any(present[p] and region.get(p) == "Italy" for p in pools)
            if spain_present and italy_present:
                geo = "shared"
            elif spain_present:
                geo = "Spain-only"
            elif italy_present:
                geo = "Italy-only"
            else:
                geo = "absent_all_pools"
            w.writerow([vid, virus_names[vid]] + [present[p] for p in pools] + [n_present, geo])
            geo_rows.append((vid, geo))

    n_shared = sum(1 for _, g in geo_rows if g == "shared")
    n_spain = sum(1 for _, g in geo_rows if g == "Spain-only")
    n_italy = sum(1 for _, g in geo_rows if g == "Italy-only")
    n_absent = sum(1 for _, g in geo_rows if g == "absent_all_pools")

    with open(OUT_DIR / "geography_summary.tsv", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["category", "observed_count", "paper_count"])
        w.writerow(["shared", n_shared, 55])
        w.writerow(["Spain-only", n_spain, 32])
        w.writerow(["Italy-only", n_italy, 5])
        w.writerow(["absent_in_all_pools_at_threshold", n_absent, 0])

    print(f"virus_ids={len(virus_pool_counts)} shared={n_shared} spain_only={n_spain} "
          f"italy_only={n_italy} absent_all_pools={n_absent} "
          f"(paper: shared=55 spain_only=32 italy_only=5, total=92)")


if __name__ == "__main__":
    main()
