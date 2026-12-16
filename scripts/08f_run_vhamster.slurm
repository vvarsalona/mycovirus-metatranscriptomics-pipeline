#!/bin/bash
#SBATCH --job-name=vhamster_run
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=04:00:00
#SBATCH --array=0-2
#SBATCH --output=logs/08f_run_vhamster_%a.log

cd /projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
module load Miniconda3/25.11.1-1
source activate vhamster
export CUDA_VISIBLE_DEVICES=""

SETS=(paper_curated_109 my_curated controls)
SET=${SETS[$SLURM_ARRAY_TASK_ID]}

mkdir -p results/08_vhamster/${SET}_out

time vhamster --fasta results/08_vhamster/${SET}.fasta \
  --output results/08_vhamster/${SET}_out \
  --prefix ${SET} \
  --ensemble-dir results/08_vhamster/vhamster_models \
  --genomad-db results/08_vhamster/vhamster_models/genomad_db \
  --num-workers 8 \
  --model-scores --save-features

echo "RUN_DONE set=${SET} exit=$?"
