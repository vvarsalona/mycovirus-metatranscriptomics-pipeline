#!/bin/bash
#SBATCH --job-name=segment_pairing
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:15:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --output=logs/real_05k_segment_pairing_%j.out
#SBATCH --error=logs/real_05k_segment_pairing_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

python3 scripts/05k_segment_pairing.py

TS=$(date -Iseconds)
echo -e "${TS}\treal_05k_segment_pairing\tpython3\t$(python3 --version 2>&1)\tMade multi-segment virus structure explicit (virus_id+segment schema per CLAUDE.md), extracted original 'segment N'/'segment RNAn' descriptors from paper-anchored hits, added best-effort keyword-based genome_type. Produced final results/05_curated_viruses.tsv/.fasta\tNA" >> docs/run_manifest.tsv

echo "DONE segment_pairing"
