#!/bin/bash
#SBATCH --job-name=dl_subset
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --output=logs/01_download_subset_%j.out
#SBATCH --error=logs/01_download_subset_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

START=$(date +%s)

tail -n +2 config/subset_pools.tsv | while IFS=$'\t' read -r run exp samp pool region reads bases bytes ftp; do
  outdir="data/raw/${pool}"
  mkdir -p "$outdir"

  r1="$outdir/${run}_1.fastq.gz"
  r2="$outdir/${run}_2.fastq.gz"
  if [ -s "$r1" ] && [ -s "$r2" ]; then
    echo "SKIP (exists): $pool ($run)"
    continue
  fi

  echo "=== $pool ($run): prefetch ==="
  prefetch --max-size 100G -O work "$run"

  echo "=== $pool ($run): fasterq-dump ==="
  fasterq-dump --split-files --threads 4 \
    --seq-defline '@$ac.$si/$ri' --qual-defline '+' \
    -O "$outdir" "work/$run/$run.sra"

  echo "=== $pool ($run): gzip ==="
  gzip -f "$outdir/${run}_1.fastq" "$outdir/${run}_2.fastq"

  rm -rf "work/$run"
done

END=$(date +%s)
ELAPSED=$((END-START))
echo "Download wall time (3 pools, paired-end, prefetch+fasterq-dump): ${ELAPSED}s"

md5sum data/raw/*/*.fastq.gz >> results/MANIFEST.md5

TS=$(date -Iseconds)
echo -e "${TS}\t01_download\tsra-tools\t$(prefetch --version 2>&1 | head -1 | awk '{print $NF}')\tStage 01 subset download (3 pools: BCS7,BCS15,BCS17) via prefetch+fasterq-dump, ${ELAPSED}s wall\tNA" >> docs/run_manifest.tsv

echo "DONE"
