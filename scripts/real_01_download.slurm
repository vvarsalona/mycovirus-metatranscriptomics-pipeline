#!/bin/bash
#SBATCH --job-name=real_dl
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --array=1-29
#SBATCH --output=logs/real_01_download_%A_%a.out
#SBATCH --error=logs/real_01_download_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

LINE=$((SLURM_ARRAY_TASK_ID + 1))
IFS=$'\t' read -r run exp samp pool region reads bases bytes ftp <<< "$(sed -n "${LINE}p" config/pools.tsv)"

echo "=== Task $SLURM_ARRAY_TASK_ID: pool $pool ($run) ==="
outdir="data/raw/${pool}"
mkdir -p "$outdir"

r1="$outdir/${run}_1.fastq.gz"
r2="$outdir/${run}_2.fastq.gz"
if [ -s "$r1" ] && [ -s "$r2" ]; then
  echo "SKIP (exists): $pool ($run)"
  exit 0
fi

T0=$(date +%s)
prefetch --max-size 100G -O "work/real_dl_${pool}" "$run"

mkdir -p "work/real_dl_${pool}/tmp"
fasterq-dump --split-files --threads 4 \
  --seq-defline '@$ac.$si/$ri' --qual-defline '+' \
  --temp "work/real_dl_${pool}/tmp" \
  -O "$outdir" "work/real_dl_${pool}/${run}/${run}.sra"

gzip -f "$outdir/${run}_1.fastq" "$outdir/${run}_2.fastq"
rm -rf "work/real_dl_${pool}"
T1=$(date +%s)

echo "DONE pool=$pool run=$run elapsed=$((T1-T0))s"

TS=$(date -Iseconds)
echo -e "${TS}\treal_01_download\tsra-tools\t3.4.1\tReal run Stage 01: pool ${pool} (${run}) downloaded in $((T1-T0))s, array task ${SLURM_ARRAY_TASK_ID}\tNA" >> docs/run_manifest.tsv
