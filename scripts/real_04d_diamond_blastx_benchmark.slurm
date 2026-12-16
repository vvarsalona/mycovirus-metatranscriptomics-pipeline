#!/bin/bash
#SBATCH --job-name=diamond_blastx_bench
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --output=logs/real_04d_diamond_blastx_bench_%j.out
#SBATCH --error=logs/real_04d_diamond_blastx_bench_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

POOL=BCS17
QUERY="work/blastdb_filtered/${POOL}_contigs_gt1000.fasta"
DB="data/ref/nr_db/nr"
OUTFMT="6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen staxids sscinames sskingdoms stitle"

mkdir -p results/04_viral_id_nr_benchmark

echo "=== pool=$POOL contigs=$(grep -c '^>' "$QUERY") ==="

echo "=== RUN 1: default (fast) sensitivity ==="
/usr/bin/time -v diamond blastx \
  --db "$DB" \
  --query "$QUERY" \
  --out "results/04_viral_id_nr_benchmark/${POOL}_vs_nr_default.tsv" \
  --outfmt $OUTFMT \
  --evalue 1e-5 \
  --max-target-seqs 5 \
  --threads "${SLURM_CPUS_PER_TASK}" \
  2> "logs/real_04d_${POOL}_default_time.log"
echo "default: $(wc -l < results/04_viral_id_nr_benchmark/${POOL}_vs_nr_default.tsv) hit lines, $(cut -f1 results/04_viral_id_nr_benchmark/${POOL}_vs_nr_default.tsv | sort -u | wc -l) unique contigs with a hit"

echo "=== RUN 2: --sensitive ==="
/usr/bin/time -v diamond blastx \
  --db "$DB" \
  --query "$QUERY" \
  --out "results/04_viral_id_nr_benchmark/${POOL}_vs_nr_sensitive.tsv" \
  --outfmt $OUTFMT \
  --evalue 1e-5 \
  --max-target-seqs 5 \
  --sensitive \
  --threads "${SLURM_CPUS_PER_TASK}" \
  2> "logs/real_04d_${POOL}_sensitive_time.log"
echo "sensitive: $(wc -l < results/04_viral_id_nr_benchmark/${POOL}_vs_nr_sensitive.tsv) hit lines, $(cut -f1 results/04_viral_id_nr_benchmark/${POOL}_vs_nr_sensitive.tsv | sort -u | wc -l) unique contigs with a hit"

echo "=== timing summary ==="
echo "--- default ---"
grep -E "Elapsed|Maximum resident" "logs/real_04d_${POOL}_default_time.log"
echo "--- sensitive ---"
grep -E "Elapsed|Maximum resident" "logs/real_04d_${POOL}_sensitive_time.log"

TS=$(date -Iseconds)
echo -e "${TS}\treal_04d_diamond_blastx_benchmark\tdiamond\t2.2.9\tBenchmarked diamond blastx vs nr.dmnd on pool ${POOL} (17930 contigs>1000nt), default vs --sensitive mode, timings in logs/real_04d_${POOL}_*_time.log\tNA" >> docs/run_manifest.tsv

echo "DONE diamond_blastx_benchmark"
