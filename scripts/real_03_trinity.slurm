#!/bin/bash
#SBATCH --job-name=real_trinity
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=128G
#SBATCH --array=1-29
#SBATCH --output=logs/real_03_trinity_%A_%a.out
#SBATCH --error=logs/real_03_trinity_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

LINE=$((SLURM_ARRAY_TASK_ID + 1))
IFS=$'\t' read -r run exp samp pool region reads bases bytes ftp <<< "$(sed -n "${LINE}p" config/pools.tsv)"

echo "=== Task $SLURM_ARRAY_TASK_ID: pool $pool ($run) ==="

WORK="work/real_trinity_${pool}"
mkdir -p "$WORK" results/03_assembly_stats

indir="data/clean/${pool}"

echo "=== fixing read names (Trinity v2.5.1 requires /1 /2 suffix; strip any existing mate suffix first so this is idempotent regardless of whether fasterq-dump already added one) ==="
zcat "$indir/${run}_clean_1.fastq.gz" | awk '
  NR%4==1{split($0,a," "); id=a[1]; sub(/^@/,"",id); sub(/\/[12]$/,"",id); print "@" id "/1"; next}
  NR%4==3{print "+"; next}
  {print}
' | gzip > "$WORK/${run}_fixed_1.fastq.gz"
zcat "$indir/${run}_clean_2.fastq.gz" | awk '
  NR%4==1{split($0,a," "); id=a[1]; sub(/^@/,"",id); sub(/\/[12]$/,"",id); print "@" id "/2"; next}
  NR%4==3{print "+"; next}
  {print}
' | gzip > "$WORK/${run}_fixed_2.fastq.gz"

clean_pairs=$(( $(zcat "$WORK/${run}_fixed_1.fastq.gz" | wc -l) / 4 ))
echo "Clean pairs for $pool: $clean_pairs"

echo "=== Trinity assembly (capped at 8h wall / 128G mem per user instruction) ==="
T0=$(date +%s)
set +e
Trinity --seqType fq --max_memory 120G --CPU 32 \
  --left "$WORK/${run}_fixed_1.fastq.gz" \
  --right "$WORK/${run}_fixed_2.fastq.gz" \
  --output "$WORK/trinity_out" \
  --full_cleanup \
  > "logs/real_03_trinity_run_${pool}.log" 2>&1
TRINITY_EXIT=$?
set -e
T1=$(date +%s)
ELAPSED=$((T1-T0))

echo "Trinity wall time for pool $pool ($clean_pairs pairs): ${ELAPSED}s (exit code $TRINITY_EXIT)"

TS=$(date -Iseconds)
echo -e "${TS}\treal_03_assembly\tTrinity\tTrinity-v2.5.1\tReal run Stage 03: pool ${pool} (${run}), ${clean_pairs} clean pairs, Trinity ${ELAPSED}s, 32 CPU/120G cap/8h cap, exit=${TRINITY_EXIT}, array task ${SLURM_ARRAY_TASK_ID}\tNA" >> docs/run_manifest.tsv

if [ "$TRINITY_EXIT" -eq 0 ] && [ -s "$WORK/trinity_out.Trinity.fasta" ]; then
  seqkit stats "$WORK/trinity_out.Trinity.fasta" > "results/03_assembly_stats/real_${pool}_${clean_pairs}pairs_stats.tsv"
  mkdir -p results/assemblies
  cp "$WORK/trinity_out.Trinity.fasta" "results/assemblies/${pool}_Trinity.fasta"
  echo "DONE pool=$pool clean_pairs=$clean_pairs trinity_elapsed=$ELAPSED trinity_exit=$TRINITY_EXIT"
else
  echo "Trinity FAILED or hit a resource cap for pool $pool (exit $TRINITY_EXIT) -- check logs/real_03_trinity_run_${pool}.log"
  exit 1
fi
