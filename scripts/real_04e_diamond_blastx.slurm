#!/bin/bash
#SBATCH --job-name=real_diamond_blastx
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --array=1-29
#SBATCH --output=logs/real_04e_diamond_blastx_%A_%a.out
#SBATCH --error=logs/real_04e_diamond_blastx_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

LINE=$((SLURM_ARRAY_TASK_ID + 1))
IFS=$'\t' read -r run exp samp pool region reads bases bytes ftp <<< "$(sed -n "${LINE}p" config/pools.tsv)"

echo "=== Task $SLURM_ARRAY_TASK_ID: pool $pool ==="

QUERY="work/blastdb_filtered/${pool}_contigs_gt1000.fasta"
if [ ! -s "$QUERY" ]; then
  echo "ERROR: $QUERY missing or empty, cannot proceed for pool $pool"
  exit 1
fi

mkdir -p results/04_viral_id_nr

OUT="results/04_viral_id_nr/${pool}_vs_nr.tsv"
if [ -s "$OUT" ]; then
  echo "SKIP (exists): $OUT already present, assuming prior successful run"
  exit 0
fi

OUTFMT="6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen staxids sscinames sskingdoms stitle"

diamond blastx \
  --db data/ref/nr_db/nr \
  --query "$QUERY" \
  --out "$OUT" \
  --outfmt $OUTFMT \
  --evalue 1e-5 \
  --max-target-seqs 5 \
  --threads "${SLURM_CPUS_PER_TASK}"

hits=$(wc -l < "$OUT")
uniq=$(cut -f1 "$OUT" | sort -u | wc -l)
total=$(grep -c "^>" "$QUERY")
echo "pool=$pool query_contigs=$total hit_lines=$hits unique_contigs_with_hit=$uniq"

TS=$(date -Iseconds)
echo -e "${TS}\treal_04e_diamond_blastx\tdiamond\t2.2.9\tReal run Stage 04 (nr screen): pool ${pool}, default/fast sensitivity, ${total} query contigs, ${hits} hit lines, ${uniq} unique contigs with a hit, array task ${SLURM_ARRAY_TASK_ID}\tNA" >> docs/run_manifest.tsv

echo "DONE pool=$pool"
