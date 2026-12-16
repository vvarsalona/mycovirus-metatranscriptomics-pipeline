#!/bin/bash
#SBATCH --job-name=ref_anchored_regroup
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --output=logs/real_05i_reference_anchored_regroup_%j.out
#SBATCH --error=logs/real_05i_reference_anchored_regroup_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

echo "=== blastn ALL 1568 representatives vs B. cinerea genome (host/EVE screen) ==="
blastn -query results/05_curation/all_representatives.fasta \
  -db work/blastdb_host/bcinerea_genome \
  -out results/05_curation/all_representatives_vs_bcinerea_genome.tsv \
  -outfmt "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qlen slen qcovs stitle" \
  -evalue 1e-10 -max_target_seqs 3 -num_threads "${SLURM_CPUS_PER_TASK}"

echo "=== flagging host/EVE matches across all representatives ==="
python3 scripts/05j_flag_host_all_reps.py

echo "=== reference-anchored cross-pool regrouping ==="
python3 scripts/05i_reference_anchored_groups.py

TS=$(date -Iseconds)
echo -e "${TS}\treal_05i_reference_anchored_regroup\tpython3\t$(python3 --version 2>&1)\tReplaced Stage05e's direct-sequence-clustering virus groups (725, badly over-split -- see docs/STAGE05_regroup_fix_2026-12-01.md) with reference-anchored grouping (group by normalized best-hit virus name instead of candidate-vs-candidate identity); also extended host/EVE BLASTn screen to all 1568 representatives (previously only the 725 old cluster reps)\tNA" >> docs/run_manifest.tsv

echo "DONE reference_anchored_regroup"
