#!/usr/bin/env python3
"""
Stage 08c: build controls.fasta -- 6 reference viruses with known hosts,
taken from accessions in the paper's trees, per CLAUDE.md Section 7.
Fetches the full GenBank record for each (not just efetch fasta) so the
organism/host annotation can be checked before trusting it as a labeled
control, as CLAUDE.md explicitly requires.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path("/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics")
OUT_DIR = ROOT / "results" / "08_vhamster"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CONTROLS = [
    ("EU770623", "Ourmia_melon_virus", "plant"),
    ("J02363", "Sindbis_virus", "animal"),
    ("V00642", "Enterobacteria_phage_MS2", "prokaryote"),
    ("GQ365709", "Sclerotinia_sclerotiorum_hypovirulence-associated_DNA_virus_1", "fungi"),
    ("KY230625", "Bemisia-associated_genomovirus_NfO", "animal_host_expected"),
    ("M92355", "Leishmania_RNA_virus_1-1", "protist"),
]


def fetch(accession, fmt):
    result = subprocess.run(
        ["efetch", "-db", "nuccore", "-id", accession, "-format", fmt],
        capture_output=True, text=True, timeout=60,
    )
    return result.stdout


def main():
    out_fasta = OUT_DIR / "controls.fasta"
    verify_log = OUT_DIR / "controls_verification.txt"

    with open(out_fasta, "w") as ffa, open(verify_log, "w") as vlog:
        for accession, name, expected_host in CONTROLS:
            gb_text = fetch(accession, "gb")
            org_match = re.search(r"ORGANISM\s+(.+)", gb_text)
            organism = org_match.group(1).strip() if org_match else "UNKNOWN"
            host_match = re.search(r'/host="([^"]+)"', gb_text)
            host_field = host_match.group(1) if host_match else "(no /host field in record)"

            fasta_text = fetch(accession, "fasta")
            lines = fasta_text.strip().split("\n")
            if not lines or not lines[0].startswith(">"):
                vlog.write(f"{accession}\t{name}\tFETCH_FAILED\n")
                print(f"FAIL fetching {accession} ({name})")
                continue
            seq = "".join(lines[1:])

            header = f"{accession}|U|control_{expected_host}"
            ffa.write(f">{header}\n")
            for i in range(0, len(seq), 70):
                ffa.write(seq[i:i+70] + "\n")

            line = (f"{accession}\t{name}\texpected_host={expected_host}\t"
                    f"GenBank_ORGANISM={organism}\tGenBank_host_field={host_field}\t"
                    f"seq_len={len(seq)}")
            vlog.write(line + "\n")
            print(line)

    print(f"\nwrote {out_fasta} and {verify_log}")


if __name__ == "__main__":
    main()
