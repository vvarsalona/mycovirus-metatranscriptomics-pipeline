#!/bin/bash
#SBATCH --job-name=host_filter
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --output=logs/real_05g_host_filter_%j.out
#SBATCH --error=logs/real_05g_host_filter_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

mkdir -p work/blastdb_host

echo "=== preparing B. cinerea genome BLAST db (if not already built) ==="
if [ ! -s work/blastdb_host/bcinerea_genome.nin ] && [ ! -s work/blastdb_host/bcinerea_genome.ndb ]; then
  zcat data/ref/bcinerea_genome/GCF_000143535.2_ASM14353v4_genomic.fna.gz > work/blastdb_host/bcinerea_genome.fna
  makeblastdb -in work/blastdb_host/bcinerea_genome.fna -dbtype nucl -out work/blastdb_host/bcinerea_genome
else
  echo "SKIP (db already exists)"
fi

echo "=== extracting virus_group representative nucleotide sequences ==="
python3 scripts/05g_extract_rep_nt.py

echo "=== blastn representatives vs B. cinerea genome ==="
blastn -query results/05_curation/virus_groups_rep_nt.fasta \
  -db work/blastdb_host/bcinerea_genome \
  -out results/05_curation/virus_groups_vs_bcinerea_genome.tsv \
  -outfmt "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen qcovs stitle" \
  -evalue 1e-10 -max_target_seqs 3 -num_threads "${SLURM_CPUS_PER_TASK}"

echo "=== flagging likely host / EVE matches ==="
python3 scripts/05h_flag_host_matches.py

TS=$(date -Iseconds)
blastn_ver=$(blastn -version 2>&1 | head -1)
echo -e "${TS}\treal_05g_host_filter\tblastn\t${blastn_ver}\tScreened 725 virus_group representatives against B. cinerea genome (GCF_000143535.2) to flag likely host sequence/endogenized viral elements: pident>=95 and qcovs>=80 flagged as likely_host_or_eve\tNA" >> docs/run_manifest.tsv

echo "DONE host_filter"
