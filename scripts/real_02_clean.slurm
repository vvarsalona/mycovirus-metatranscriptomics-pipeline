#!/bin/bash
#SBATCH --job-name=real_clean
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --array=1-29
#SBATCH --output=logs/real_02_clean_%A_%a.out
#SBATCH --error=logs/real_02_clean_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

LINE=$((SLURM_ARRAY_TASK_ID + 1))
IFS=$'\t' read -r run exp samp pool region reads bases bytes ftp <<< "$(sed -n "${LINE}p" config/pools.tsv)"

echo "=== Task $SLURM_ARRAY_TASK_ID: pool $pool ($run) ==="

indir="data/raw/${pool}"
outdir="data/clean/${pool}"
mkdir -p "$outdir" results/01_read_stats

r1="$indir/${run}_1.fastq.gz"
r2="$indir/${run}_2.fastq.gz"

BBMAP_RESOURCES=$(dirname "$(readlink -f "$(which bbduk.sh)")")/resources
RRNA_REF="data/ref/bcinerea_rrna_dedup.fasta"

raw_pairs=$(( $(zcat "$r1" | wc -l) / 4 ))

T0=$(date +%s)
bbduk.sh -Xmx28g threads=8 \
  in1="$r1" in2="$r2" \
  out1="$outdir/${run}_trimmed_1.fastq.gz" out2="$outdir/${run}_trimmed_2.fastq.gz" \
  ref="$BBMAP_RESOURCES/adapters.fa,$BBMAP_RESOURCES/phix174_ill.ref.fa.gz" \
  ktrim=r k=23 mink=11 hdist=1 tpe tbo \
  qtrim=rl trimq=10 minlen=50 \
  stats="$outdir/${run}_bbduk_adapter_stats.txt" \
  2> "$outdir/${run}_bbduk_adapter.log"
T1=$(date +%s)

bbduk.sh -Xmx28g threads=8 \
  in1="$outdir/${run}_trimmed_1.fastq.gz" in2="$outdir/${run}_trimmed_2.fastq.gz" \
  out1="$outdir/${run}_clean_1.fastq.gz" out2="$outdir/${run}_clean_2.fastq.gz" \
  ref="$RRNA_REF" k=31 \
  stats="$outdir/${run}_bbduk_rrna_stats.txt" \
  2> "$outdir/${run}_bbduk_rrna.log"
T2=$(date +%s)

clean_pairs=$(( $(zcat "$outdir/${run}_clean_1.fastq.gz" | wc -l) / 4 ))

echo "DONE pool=$pool run=$run raw_pairs=$raw_pairs clean_pairs=$clean_pairs adapter_time=$((T1-T0))s rrna_time=$((T2-T1))s"

TS=$(date -Iseconds)
echo -e "${TS}\treal_02_cleaning\tbbduk.sh\tBBTools 40.05\tReal run Stage 02: pool ${pool} (${run}), bcinerea-specific rRNA ref (NOT SILVA), raw=${raw_pairs} clean=${clean_pairs} pairs, adapter_time=$((T1-T0))s rrna_time=$((T2-T1))s, array task ${SLURM_ARRAY_TASK_ID}\tNA" >> docs/run_manifest.tsv
