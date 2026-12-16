#!/bin/bash
#SBATCH --job-name=06c_aggregate
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:20:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --output=logs/real_06c_aggregate_%j.out
#SBATCH --error=logs/real_06c_aggregate_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

python3 scripts/06c_aggregate_abundance.py
python3 scripts/06d_plot_bubbles.py

TS=$(date -Iseconds)
echo -e "${TS}\treal_06c_aggregate_and_plot\tpython3\t$(python3 --version 2>&1)\tAggregated per-pool bwa idxstats into reference/virus x pool read-count matrices, applied >500-read presence threshold, computed geography summary (shared/Spain-only/Italy-only) vs paper's 55/32/5, and plotted Fig1/Fig2-style bubble charts\tNA" >> docs/run_manifest.tsv

echo "DONE aggregate_and_plot"
