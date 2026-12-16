#!/bin/bash
#SBATCH --job-name=crosspool_cluster
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=logs/real_05e_crosspool_cluster_%j.out
#SBATCH --error=logs/real_05e_crosspool_cluster_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

mkdir -p work/mmseqs_tmp/crosspool

mmseqs easy-cluster results/05_curation/orf_best.fasta \
  results/05_curation/virus_groups \
  work/mmseqs_tmp/crosspool \
  --min-seq-id 0.95 -c 0.8 --cov-mode 0 --cluster-mode 2 \
  --threads "${SLURM_CPUS_PER_TASK}" -v 2

rm -rf work/mmseqs_tmp/crosspool

n_members=$(wc -l < results/05_curation/virus_groups_cluster.tsv)
n_groups=$(cut -f1 results/05_curation/virus_groups_cluster.tsv | sort -u | wc -l)
echo "members=$n_members virus_groups=$n_groups"

python3 scripts/05f_summarize_virus_groups.py

TS=$(date -Iseconds)
mmseqs_ver=$(mmseqs version)
echo -e "${TS}\treal_05e_crosspool_cluster\tmmseqs2\t${mmseqs_ver}\tCross-pool protein clustering of orf_best.fasta (1568 representatives' best ORFs): easy-cluster --min-seq-id 0.95 -c 0.8 --cov-mode 0 --cluster-mode 2, collapses same virus found in multiple pools into one virus_group\tNA" >> docs/run_manifest.tsv

echo "DONE crosspool_cluster"
