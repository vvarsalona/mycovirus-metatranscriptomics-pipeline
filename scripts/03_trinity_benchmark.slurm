#!/bin/bash
#SBATCH --job-name=trinity_bench
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --output=logs/03_trinity_benchmark_%j.out
#SBATCH --error=logs/03_trinity_benchmark_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

POOL=BCS7
RUN=SRR11783493
TARGET_PAIRS=5000000
CLEAN_R1="data/clean/${POOL}/${RUN}_clean_1.fastq.gz"
CLEAN_R2="data/clean/${POOL}/${RUN}_clean_2.fastq.gz"

mkdir -p work/trinity_bench results/03_assembly_stats

total_pairs=$(( $(zcat "$CLEAN_R1" | wc -l) / 4 ))
frac=$(python3 -c "print(min(1.0, ${TARGET_PAIRS}/${total_pairs}))")
echo "Pool $POOL: $total_pairs cleaned pairs available; subsampling fraction=$frac for ~${TARGET_PAIRS} pairs"

seqkit sample -p "$frac" -s 100 "$CLEAN_R1" -o work/trinity_bench/${RUN}_sub_1.fastq.gz
seqkit sample -p "$frac" -s 100 "$CLEAN_R2" -o work/trinity_bench/${RUN}_sub_2.fastq.gz

sub_pairs=$(( $(zcat work/trinity_bench/${RUN}_sub_1.fastq.gz | wc -l) / 4 ))
echo "Subsampled to $sub_pairs read pairs"

echo "=== Trinity assembly (benchmark subsample) ==="
T0=$(date +%s)
Trinity --seqType fq --max_memory 60G --CPU 16 \
  --left work/trinity_bench/${RUN}_sub_1.fastq.gz \
  --right work/trinity_bench/${RUN}_sub_2.fastq.gz \
  --output work/trinity_bench/trinity_out \
  --full_cleanup \
  2>&1 | tee logs/03_trinity_benchmark_run.log
T1=$(date +%s)
ELAPSED=$((T1-T0))
echo "Trinity wall time for $sub_pairs read pairs: ${ELAPSED}s"

seqkit stats work/trinity_bench/trinity_out.Trinity.fasta > results/03_assembly_stats/benchmark_${POOL}_${sub_pairs}pairs_stats.tsv
cat results/03_assembly_stats/benchmark_${POOL}_${sub_pairs}pairs_stats.tsv

TS=$(date -Iseconds)
echo -e "${TS}\t03_assembly_benchmark\tTrinity\t$(Trinity --version 2>&1 | head -1)\tBenchmark: ${sub_pairs} read pairs (subsampled from ${POOL}/${RUN}) assembled in ${ELAPSED}s, 16 CPU / 60G mem cap\tNA" >> docs/run_manifest.tsv

echo "DONE sub_pairs=$sub_pairs elapsed=$ELAPSED"
