#!/bin/bash
#SBATCH --job-name=download_nr
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_long
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=logs/real_04b_download_nr_%j.out
#SBATCH --error=logs/real_04b_download_nr_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

mkdir -p data/ref/nr_db
cd data/ref/nr_db

BASE_NR=https://ftp.ncbi.nlm.nih.gov/blast/db/FASTA
BASE_TAX=https://ftp.ncbi.nlm.nih.gov/pub/taxonomy

fetch() {
  local url="$1" out="$2"
  if [ -s "$out" ]; then
    echo "SKIP (exists): $out"
  else
    echo "FETCH: $url -> $out"
    wget -q --tries=3 --timeout=120 -O "$out" "$url"
  fi
}

fetch "${BASE_NR}/nr.gz" nr.gz
fetch "${BASE_NR}/nr.gz.md5" nr.gz.md5
fetch "${BASE_TAX}/accession2taxid/prot.accession2taxid.FULL.gz" prot.accession2taxid.FULL.gz
fetch "${BASE_TAX}/accession2taxid/prot.accession2taxid.FULL.gz.md5" prot.accession2taxid.FULL.gz.md5
fetch "${BASE_TAX}/new_taxdump/new_taxdump.tar.gz" new_taxdump.tar.gz
fetch "${BASE_TAX}/new_taxdump/new_taxdump.tar.gz.md5" new_taxdump.tar.gz.md5

echo "=== verifying checksums ==="
for f in nr.gz prot.accession2taxid.FULL.gz new_taxdump.tar.gz; do
  expected=$(awk '{print $1}' "${f}.md5")
  actual=$(md5sum "$f" | awk '{print $1}')
  if [ "$expected" != "$actual" ]; then
    echo "CHECKSUM MISMATCH for $f: expected=$expected actual=$actual"
    exit 1
  fi
  echo "OK: $f checksum verified ($actual)"
done

echo "=== extracting nodes.dmp / names.dmp from new_taxdump.tar.gz ==="
tar -xzf new_taxdump.tar.gz nodes.dmp names.dmp

echo "=== sizes ==="
ls -la nr.gz prot.accession2taxid.FULL.gz nodes.dmp names.dmp

TS=$(date -Iseconds)
echo -e "${TS}\treal_04b_download_nr\twget/NCBI-FTP\tNA\tDownloaded nr.gz, prot.accession2taxid.FULL.gz, new_taxdump.tar.gz (nodes.dmp+names.dmp extracted); all checksums verified\tNA" >> "$ROOT/docs/run_manifest.tsv"

echo "DONE download_nr"
