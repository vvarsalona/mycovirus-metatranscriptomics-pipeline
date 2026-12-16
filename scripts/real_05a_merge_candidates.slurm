#!/bin/bash
#SBATCH --job-name=merge_candidates
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=logs/real_05a_merge_candidates_%j.out
#SBATCH --error=logs/real_05a_merge_candidates_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

python3 scripts/05a_merge_candidates.py

TS=$(date -Iseconds)
echo -e "${TS}\treal_05a_merge_candidates\tpython3\t$(python3 --version 2>&1)\tMerged Stage04 BLASTn-vs-paper-viruses + DIAMOND-vs-nr screens into per-pool candidate tables (results/05_curation/<pool>_candidates.tsv) and candidate FASTAs\tNA" >> docs/run_manifest.tsv

echo "DONE merge_candidates"
