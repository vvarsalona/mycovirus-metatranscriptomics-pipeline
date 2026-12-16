#!/bin/bash
#SBATCH --job-name=viral_id_bench
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --output=logs/04_viral_id_benchmark_%j.out
#SBATCH --error=logs/04_viral_id_benchmark_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

mkdir -p results/04_viral_id work/blastdb

ASSEMBLY="work/trinity_fullpool/trinity_out.Trinity.fasta"
VIRUS_DB="data/ref/paper_viruses.fasta"

echo "=== filter contigs > 1000 nt (CLAUDE.md Stage 04 criterion) ==="
seqkit seq -m 1001 "$ASSEMBLY" > work/blastdb/BCS7_contigs_gt1000.fasta
echo "Contigs total: $(grep -c '^>' "$ASSEMBLY")"
echo "Contigs > 1000nt: $(grep -c '^>' work/blastdb/BCS7_contigs_gt1000.fasta)"

echo "=== build BLASTn database from ground-truth paper viruses ==="
T0=$(date +%s)
makeblastdb -in "$VIRUS_DB" -dbtype nucl -out work/blastdb/paper_viruses
T1=$(date +%s)
echo "makeblastdb: $((T1-T0))s"

echo "=== BLASTn: BCS7 contigs (>1000nt) vs paper's 129 ground-truth viruses ==="
T2=$(date +%s)
blastn -query work/blastdb/BCS7_contigs_gt1000.fasta \
  -db work/blastdb/paper_viruses \
  -out results/04_viral_id/BCS7_vs_paper_viruses.tsv \
  -outfmt '6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen stitle' \
  -evalue 1e-10 -max_target_seqs 5 -num_threads 16
T3=$(date +%s)
echo "blastn: $((T3-T2))s"

echo "=== summary ==="
total_contigs=$(grep -c '^>' work/blastdb/BCS7_contigs_gt1000.fasta)
hit_contigs=$(cut -f1 results/04_viral_id/BCS7_vs_paper_viruses.tsv | sort -u | wc -l)
echo "Contigs >1000nt: $total_contigs"
echo "Contigs with a viral BLASTn hit (evalue<1e-10): $hit_contigs"
echo "--- top hits by contig (best bitscore per query) ---"
sort -k1,1 -k12,12gr results/04_viral_id/BCS7_vs_paper_viruses.tsv | awk '!seen[$1]++' | head -30

TS=$(date -Iseconds)
echo -e "${TS}\t04_viral_id_benchmark\tblastn\t$(blastn -version | head -1)\tStage 04 benchmark: BLASTn of BCS7 full-pool contigs (>1000nt, n=${total_contigs}) vs 129 ground-truth paper viruses; makeblastdb ${T1}-${T0}s, blastn ${T3}-${T2}s, ${hit_contigs} contigs with hits\tNA" >> docs/run_manifest.tsv

echo "DONE total_contigs=$total_contigs hit_contigs=$hit_contigs makeblastdb_time=$((T1-T0)) blastn_time=$((T3-T2))"
