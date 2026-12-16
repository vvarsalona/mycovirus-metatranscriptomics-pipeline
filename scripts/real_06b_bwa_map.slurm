#!/bin/bash
#SBATCH --job-name=bwa_map
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --array=0-28
#SBATCH --output=logs/real_06b_bwa_map_%A_%a.out
#SBATCH --error=logs/real_06b_bwa_map_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

mapfile -t POOLS < <(awk -F'\t' 'NR>1{print $4}' config/pools.tsv)
mapfile -t RUNS  < <(awk -F'\t' 'NR>1{print $1}' config/pools.tsv)

POOL=${POOLS[$SLURM_ARRAY_TASK_ID]}
RUN=${RUNS[$SLURM_ARRAY_TASK_ID]}

REF=results/06_abundance/ref/curated_viruses.fasta
R1=data/clean/${POOL}/${RUN}_clean_1.fastq.gz
R2=data/clean/${POOL}/${RUN}_clean_2.fastq.gz

OUT_BAM_DIR=results/06_abundance/bam
OUT_IDX_DIR=results/06_abundance/idxstats
OUT_FLAG_DIR=results/06_abundance/flagstat
mkdir -p "$OUT_BAM_DIR" "$OUT_IDX_DIR" "$OUT_FLAG_DIR"

echo "pool=${POOL} run=${RUN} R1=${R1} R2=${R2}"
test -s "$R1"
test -s "$R2"

SORTED_BAM=${OUT_BAM_DIR}/${POOL}.sorted.bam
PRIMARY_BAM=${OUT_BAM_DIR}/${POOL}.primary.bam

bwa mem -t "${SLURM_CPUS_PER_TASK}" -R "@RG\tID:${POOL}\tSM:${POOL}" "$REF" "$R1" "$R2" \
  | samtools sort -@ "${SLURM_CPUS_PER_TASK}" -o "$SORTED_BAM" -
samtools index "$SORTED_BAM"
samtools flagstat "$SORTED_BAM" > "${OUT_FLAG_DIR}/${POOL}.flagstat.txt"

# primary mapped alignments only: drop unmapped(0x4), secondary(0x100), supplementary(0x800)
samtools view -bh -F 0x904 "$SORTED_BAM" > "$PRIMARY_BAM"
samtools index "$PRIMARY_BAM"
samtools idxstats "$PRIMARY_BAM" > "${OUT_IDX_DIR}/${POOL}.idxstats.tsv"

rm -f "$SORTED_BAM" "${SORTED_BAM}.bai"

TS=$(date -Iseconds)
echo -e "${TS}\treal_06b_bwa_map\tpool=${POOL}\t$(bwa 2>&1 | grep Version)\tMapped cleaned reads to curated virus set; primary-mapped read counts per reference written to idxstats\tNA" >> docs/run_manifest.tsv

echo "DONE bwa_map pool=${POOL}"
