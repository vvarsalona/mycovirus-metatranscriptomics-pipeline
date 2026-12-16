#!/bin/bash
#SBATCH --job-name=real_viral_id
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --array=1-29
#SBATCH --output=logs/real_04_viral_id_%A_%a.out
#SBATCH --error=logs/real_04_viral_id_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

LINE=$((SLURM_ARRAY_TASK_ID + 1))
IFS=$'\t' read -r run exp samp pool region reads bases bytes ftp <<< "$(sed -n "${LINE}p" config/pools.tsv)"

echo "=== Task $SLURM_ARRAY_TASK_ID: pool $pool ==="

mkdir -p work/blastdb_filtered results/04_viral_id

ASSEMBLY="results/assemblies/${pool}_Trinity.fasta"
if [ ! -s "$ASSEMBLY" ]; then
  echo "ERROR: $ASSEMBLY missing or empty, cannot proceed for pool $pool"
  exit 1
fi

seqkit seq -m 1001 "$ASSEMBLY" > "work/blastdb_filtered/${pool}_contigs_gt1000.fasta"
total=$(grep -c "^>" "$ASSEMBLY")
gt1000=$(grep -c "^>" "work/blastdb_filtered/${pool}_contigs_gt1000.fasta" || true)

echo "pool=$pool total_contigs=$total contigs_gt1000=$gt1000"

blastn -query "work/blastdb_filtered/${pool}_contigs_gt1000.fasta" \
  -db work/blastdb/paper_viruses \
  -out "results/04_viral_id/${pool}_vs_paper_viruses.tsv" \
  -outfmt "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen stitle" \
  -evalue 1e-10 -max_target_seqs 5 -num_threads 8

if [ ! -f "results/04_viral_id/${pool}_vs_paper_viruses.tsv" ]; then
  echo "ERROR: blastn did not produce output for pool $pool"
  exit 1
fi

hits=$(cut -f1 "results/04_viral_id/${pool}_vs_paper_viruses.tsv" | sort -u | wc -l)
echo "pool=$pool contigs_with_viral_hit=$hits"

TS=$(date -Iseconds)
echo -e "${TS}\treal_04_viral_id\tblastn\t2.17.0+\tReal run Stage 04: pool ${pool}, ${gt1000} contigs >1000nt, ${hits} contigs with viral hit (evalue<1e-10), array task ${SLURM_ARRAY_TASK_ID}\tNA" >> docs/run_manifest.tsv

echo "DONE pool=$pool total=$total gt1000=$gt1000 hits=$hits"
