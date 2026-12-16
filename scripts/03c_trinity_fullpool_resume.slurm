#!/bin/bash
#SBATCH --job-name=trinity_fullpool
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=32
#SBATCH --mem=128G
#SBATCH --output=logs/03c_trinity_fullpool_resume_%j.out
#SBATCH --error=logs/03c_trinity_fullpool_resume_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

RUN=SRR11783493
POOL=BCS7
WORK=work/trinity_fullpool

echo "=== resuming from completed read-name fix (preprocessing already done in job 1559538) ==="
zcat "$WORK/${RUN}_fixed_1.fastq.gz" | head -n 2 || true
zcat "$WORK/${RUN}_fixed_2.fastq.gz" | head -n 2 || true

full_pairs=$(( $(zcat "$WORK/${RUN}_fixed_1.fastq.gz" | wc -l) / 4 ))
echo "Full clean pool: $full_pairs read pairs"

echo "=== Trinity assembly (full pool, capped at ask-thresholds: 8h wall / 128G mem) ==="
T2=$(date +%s)
set +e
Trinity --seqType fq --max_memory 120G --CPU 32 \
  --left "$WORK/${RUN}_fixed_1.fastq.gz" \
  --right "$WORK/${RUN}_fixed_2.fastq.gz" \
  --output "$WORK/trinity_out" \
  --full_cleanup \
  2>&1 | tee logs/03c_trinity_fullpool_run.log
TRINITY_EXIT=${PIPESTATUS[0]}
set -e
T3=$(date +%s)
ELAPSED=$((T3-T2))
echo "Trinity wall time for $full_pairs read pairs: ${ELAPSED}s (exit code $TRINITY_EXIT)"

if [ "$TRINITY_EXIT" -eq 0 ] && [ -s "$WORK/trinity_out.Trinity.fasta" ]; then
  seqkit stats "$WORK/trinity_out.Trinity.fasta" > "results/03_assembly_stats/fullpool_${POOL}_${full_pairs}pairs_stats.tsv"
  cat "results/03_assembly_stats/fullpool_${POOL}_${full_pairs}pairs_stats.tsv"
else
  echo "Trinity did NOT complete successfully (exit $TRINITY_EXIT) -- benchmark data point: a full pool ($full_pairs pairs) did not fit within the 8h/128GB pre-authorized cap, or failed for another reason (check logs/03c_trinity_fullpool_run.log)."
fi

TS=$(date -Iseconds)
echo -e "${TS}\t03_assembly_fullpool_benchmark\tTrinity\t$(Trinity --version 2>&1 | head -1)\tFull-pool benchmark (resumed): ${full_pairs} clean read pairs (BCS7/${RUN}, corrected rRNA ref) attempted in ${ELAPSED}s, 32 CPU / 120G mem cap, 8h wall cap, exit=${TRINITY_EXIT}\tNA" >> docs/run_manifest.tsv

echo "DONE full_pairs=$full_pairs trinity_elapsed=$ELAPSED trinity_exit=$TRINITY_EXIT"
