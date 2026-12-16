#!/bin/bash
#SBATCH --job-name=diamond_makedb_nr
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=300G
#SBATCH --output=logs/real_04c_diamond_makedb_%j.out
#SBATCH --error=logs/real_04c_diamond_makedb_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

cd data/ref/nr_db

diamond --version

diamond makedb \
  --in nr.gz \
  --db nr \
  --taxonmap prot.accession2taxid.FULL.gz \
  --taxonnodes nodes.dmp \
  --taxonnames names.dmp \
  --threads "${SLURM_CPUS_PER_TASK}"

ls -la nr.dmnd

TS=$(date -Iseconds)
diamond_ver=$(diamond --version 2>&1 | head -1)
echo -e "${TS}\treal_04c_diamond_makedb\tdiamond\t${diamond_ver}\tBuilt diamond db nr.dmnd from nr.gz with taxonmap=prot.accession2taxid.FULL.gz taxonnodes=nodes.dmp taxonnames=names.dmp\tNA" >> "$ROOT/docs/run_manifest.tsv"

echo "DONE diamond_makedb_nr"
