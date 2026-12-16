#!/bin/bash
#SBATCH --job-name=dereplicate
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=logs/real_05b_dereplicate_%j.out
#SBATCH --error=logs/real_05b_dereplicate_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

mkdir -p results/05_curation work/mmseqs_tmp

tail -n +2 config/pools.tsv | cut -f4 | while read -r pool; do
  FASTA="results/05_curation/${pool}_candidates.fasta"
  if [ ! -s "$FASTA" ]; then
    echo "pool=$pool SKIP (no candidates)"
    continue
  fi
  n_in=$(grep -c "^>" "$FASTA")

  OUT_PREFIX="results/05_curation/${pool}_derep"
  TMP="work/mmseqs_tmp/${pool}"
  rm -rf "$TMP"
  mkdir -p "$TMP"

  mmseqs easy-cluster "$FASTA" "$OUT_PREFIX" "$TMP" \
    --min-seq-id 0.9 -c 0.9 --cov-mode 0 --cluster-mode 2 \
    --threads "${SLURM_CPUS_PER_TASK}" -v 2 \
    > "logs/real_05b_${pool}_mmseqs.log" 2>&1

  n_out=$(grep -c "^>" "${OUT_PREFIX}_rep_seq.fasta")
  n_clusters=$(cut -f1 "${OUT_PREFIX}_cluster.tsv" | sort -u | wc -l)
  echo "pool=$pool candidates_in=$n_in representatives_out=$n_out clusters=$n_clusters"

  rm -rf "$TMP"
done

TS=$(date -Iseconds)
mmseqs_ver=$(mmseqs version)
echo -e "${TS}\treal_05b_dereplicate\tmmseqs2\t${mmseqs_ver}\tDereplicated Stage05 candidate contigs per pool: easy-cluster --min-seq-id 0.9 -c 0.9 --cov-mode 0 --cluster-mode 2 (90% identity / 90% mutual coverage, greedy-by-length so representative = longest member per CLAUDE.md Stage05 spec)\tNA" >> docs/run_manifest.tsv

echo "DONE dereplicate"
