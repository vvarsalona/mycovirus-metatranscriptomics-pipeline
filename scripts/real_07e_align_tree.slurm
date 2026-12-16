#!/bin/bash
#SBATCH --job-name=phylo_tree
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=8G
#SBATCH --array=0-8
#SBATCH --output=logs/real_07e_align_tree_%A_%a.out
#SBATCH --error=logs/real_07e_align_tree_%A_%a.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

CLADES=(mitovirus_botourmia narna_levi ssRNA_misc ssRNA_neg dsRNA_partiti dsRNA_toti_quad ssDNA hypovirus_fusarivirus endornavirus)
CLADE=${CLADES[$SLURM_ARRAY_TASK_ID]}

IN_FASTA=results/07_phylogeny/clades/${CLADE}.fasta
OUT_DIR=results/07_phylogeny/trees
mkdir -p "$OUT_DIR"

N_SEQ=$(grep -c ">" "$IN_FASTA" || echo 0)
echo "clade=${CLADE} n_seq=${N_SEQ}"

if [ "$N_SEQ" -lt 4 ]; then
  echo "SKIP ${CLADE}: only ${N_SEQ} sequences, not enough for a meaningful bootstrap tree"
  mafft --auto "$IN_FASTA" > "${OUT_DIR}/${CLADE}.aln.fasta" 2>"${OUT_DIR}/${CLADE}.mafft.log" || true
  TS=$(date -Iseconds)
  echo -e "${TS}\treal_07e_align_tree\tmafft\t$(mafft --version 2>&1)\tClade ${CLADE}: aligned only (${N_SEQ} seqs, too few for IQ-TREE bootstrap)\tNA" >> docs/run_manifest.tsv
  exit 0
fi

mafft --auto --thread "${SLURM_CPUS_PER_TASK}" "$IN_FASTA" > "${OUT_DIR}/${CLADE}.aln.fasta" 2> "${OUT_DIR}/${CLADE}.mafft.log"

trimal -in "${OUT_DIR}/${CLADE}.aln.fasta" -out "${OUT_DIR}/${CLADE}.trim.fasta" -automated1

iqtree -s "${OUT_DIR}/${CLADE}.trim.fasta" -m MFP -B 1000 -alrt 1000 -nt "${SLURM_CPUS_PER_TASK}" -pre "${OUT_DIR}/${CLADE}" -redo

TS=$(date -Iseconds)
echo -e "${TS}\treal_07e_align_tree\tiqtree\t$(iqtree --version 2>&1 | head -1)\tClade ${CLADE}: mafft --auto alignment, trimal -automated1 trim, IQ-TREE ModelFinder (-m MFP) + ultrafast bootstrap (-B 1000) + SH-aLRT (-alrt 1000), n=${N_SEQ} sequences\tNA" >> docs/run_manifest.tsv

echo "DONE ${CLADE}"
