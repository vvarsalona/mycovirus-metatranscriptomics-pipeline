#!/bin/bash
#SBATCH --job-name=env_mycoviro
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --output=logs/00_setup_envs_%j.out
#SBATCH --error=logs/00_setup_envs_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1

conda create -y -n mycoviro -c conda-forge -c bioconda \
  sra-tools bbmap trinity blast diamond bwa samtools seqkit mmseqs2 \
  mafft clustalo muscle iqtree trimal \
  python pandas biopython matplotlib seaborn

conda env export -n mycoviro --no-builds > "$ROOT/envs/mycoviro.yml"

TS=$(date -Iseconds)
{
  echo -e "${TS}\t00_setup\tconda\t$(conda --version | awk '{print $2}')\tconda create -n mycoviro (see envs/mycoviro.yml)\tNA"
} >> "$ROOT/docs/run_manifest.tsv"

echo "mycoviro env created OK"
