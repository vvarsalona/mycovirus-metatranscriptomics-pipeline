#!/usr/bin/env python3
"""
Stage 08g: merge the three VHAMSTeR runs (paper_curated_109, my_curated,
controls) with our own virus/clade metadata into one results table,
results/08_vhamster_calls.tsv, for the CLAUDE.md Stage08 analysis questions.
"""
import csv
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
VH = ROOT / "results" / "08_vhamster"
OUT = ROOT / "results" / "08_vhamster_calls.tsv"

CONTROL_EXPECTED = {
    "EU770623": "plant",
    "J02363": "animal",
    "V00642": "prokaryote",
    "GQ365709": "fungi",
    "KY230625": "animal_host_expected",
    "M92355": "protist",
}


def read_tsv(path):
    with open(path) as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def main():
    clade_by_virus = {}
    for row in read_tsv(ROOT / "results" / "07_phylogeny" / "our_rdrp_meta.tsv"):
        clade_by_virus[row["virus_id"]] = row["clade"]

    my_meta = {r["header"]: r for r in read_tsv(VH / "my_curated_meta.tsv")}
    paper_meta = {r["header"]: r for r in read_tsv(VH / "paper_curated_109_meta.tsv")}

    out_rows = []

    # --- ours ---
    genomes = read_tsv(VH / "my_curated_out" / "my_curated.genomes.tsv")
    for row in genomes:
        header = row["genome"]
        m = my_meta.get(header, {})
        virus_id = m.get("virus_id", "")
        out_rows.append({
            "dataset": "ours",
            "header": header,
            "virus_id": virus_id,
            "virus_name": m.get("virus_name", ""),
            "segment": m.get("segment", ""),
            "pool": m.get("pool", ""),
            "genome_type": m.get("genome_type", ""),
            "clade": clade_by_virus.get(virus_id, ""),
            "expected_host": "",
            "predicted_domain": row["predicted_domain"],
            "domain_confidence": row["domain_confidence"],
            "predicted_host": row["predicted_host"],
            "host_confidence": row["confidence"],
        })

    # --- paper ---
    genomes = read_tsv(VH / "paper_curated_109_out" / "paper_curated_109.genomes.tsv")
    for row in genomes:
        header = row["genome"]
        m = paper_meta.get(header, {})
        out_rows.append({
            "dataset": "paper",
            "header": header,
            "virus_id": "",
            "virus_name": m.get("virus_name", ""),
            "segment": m.get("segment", ""),
            "pool": m.get("pool", ""),
            "genome_type": "",
            "clade": "",
            "expected_host": "",
            "predicted_domain": row["predicted_domain"],
            "domain_confidence": row["domain_confidence"],
            "predicted_host": row["predicted_host"],
            "host_confidence": row["confidence"],
        })

    # --- controls ---
    genomes = read_tsv(VH / "controls_out" / "controls.genomes.tsv")
    for row in genomes:
        header = row["genome"]
        accession = header.split("|")[0]
        out_rows.append({
            "dataset": "control",
            "header": header,
            "virus_id": "",
            "virus_name": "",
            "segment": "",
            "pool": "",
            "genome_type": "",
            "clade": "",
            "expected_host": CONTROL_EXPECTED.get(accession, ""),
            "predicted_domain": row["predicted_domain"],
            "domain_confidence": row["domain_confidence"],
            "predicted_host": row["predicted_host"],
            "host_confidence": row["confidence"],
        })

    fields = ["dataset", "header", "virus_id", "virus_name", "segment", "pool",
              "genome_type", "clade", "expected_host", "predicted_domain",
              "domain_confidence", "predicted_host", "host_confidence"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        w.writeheader()
        w.writerows(out_rows)

    print(f"wrote {len(out_rows)} rows to {OUT}")
    print(f"  ours: {sum(1 for r in out_rows if r['dataset']=='ours')}")
    print(f"  paper: {sum(1 for r in out_rows if r['dataset']=='paper')}")
    print(f"  control: {sum(1 for r in out_rows if r['dataset']=='control')}")


if __name__ == "__main__":
    main()
