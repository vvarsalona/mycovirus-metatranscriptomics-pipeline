#!/bin/bash
#SBATCH --job-name=bwa_index_curated
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:15:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --output=logs/real_06a_bwa_index_%j.out
#SBATCH --error=logs/real_06a_bwa_index_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

mkdir -p results/06_abundance/ref
cp results/05_curated_viruses.fasta results/06_abundance/ref/curated_viruses.fasta
bwa index results/06_abundance/ref/curated_viruses.fasta
samtools faidx results/06_abundance/ref/curated_viruses.fasta

TS=$(date -Iseconds)
echo -e "${TS}\treal_06a_bwa_index\tbwa\t$(bwa 2>&1 | grep Version)\tIndexed Stage 05's curated virus set (106 seqs) for Stage 06 read mapping\tNA" >> docs/run_manifest.tsv

echo "DONE bwa_index"
