#!/bin/bash
#SBATCH --job-name=vhamster_smoke
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=00:30:00
#SBATCH --output=logs/08e_smoke_test_%j.log

cd /projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
module load Miniconda3/25.11.1-1
source activate vhamster
export CUDA_VISIBLE_DEVICES=""

rm -rf results/08_vhamster/smoke_test
mkdir -p results/08_vhamster/smoke_test

time vhamster --fasta results/08_vhamster/smoke_test_input/smoke.fasta \
  --output results/08_vhamster/smoke_test \
  --prefix smoke \
  --ensemble-dir results/08_vhamster/vhamster_models \
  --genomad-db results/08_vhamster/vhamster_models/genomad_db \
  --num-workers 4 \
  --model-scores --save-features

echo "SMOKE_TEST_DONE exit=$?"
