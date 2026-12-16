#!/bin/bash
#SBATCH --job-name=orf_predict
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=logs/real_05c_orf_predict_%j.out
#SBATCH --error=logs/real_05c_orf_predict_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

echo "=== combining representatives across pools ==="
python3 scripts/05c_combine_reps.py

echo "=== getorf: standard code (table 0) ==="
getorf -sequence results/05_curation/all_representatives.fasta \
  -outseq results/05_curation/orf_table0.fasta \
  -table 0 -find 1 -minsize 150 -auto

echo "=== getorf: mold/protozoan/coelenterate mitochondrial code (table 4, for mitoviruses) ==="
getorf -sequence results/05_curation/all_representatives.fasta \
  -outseq results/05_curation/orf_table4.fasta \
  -table 4 -find 1 -minsize 150 -auto

echo "=== parsing ORFs, picking longest per representative ==="
python3 scripts/05d_parse_orfs.py

TS=$(date -Iseconds)
getorf_ver=$(getorf -version 2>&1 || echo "EMBOSS:6.6.0.0")
echo -e "${TS}\treal_05c_orf_predict\tgetorf\t${getorf_ver}\tORF prediction on all 1568 within-pool representatives, standard code (table 0) and mitochondrial code (table 4), longest START-to-STOP ORF kept per sequence, complete_cds=1 if ORF covers >=90% of contig length\tNA" >> docs/run_manifest.tsv

echo "DONE orf_predict"
