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

RUN=SRR11783493
POOL=BCS7
TARGET_PAIRS=5000000
WORK=work/trinity_bench_v2
mkdir -p "$WORK" results/03_assembly_stats

echo "=== prefetch (fresh; fixing read-name format) ==="
T_PF0=$(date +%s)
prefetch --max-size 100G -O "$WORK" "$RUN"
T_PF1=$(date +%s)
echo "prefetch: $((T_PF1-T_PF0))s"

echo "=== fasterq-dump with Trinity-compatible /1 /2 read names ==="
T_FD0=$(date +%s)
fasterq-dump --split-files --threads 16 \
  --seq-defline '@$ac.$si/$ri' --qual-defline '+' \
  -O "$WORK" "$WORK/$RUN/$RUN.sra"
T_FD1=$(date +%s)
echo "fasterq-dump: $((T_FD1-T_FD0))s"
rm -rf "$WORK/$RUN"

head -2 "$WORK/${RUN}_1.fastq"
head -2 "$WORK/${RUN}_2.fastq"

total_pairs=$(( $(wc -l < "$WORK/${RUN}_1.fastq") / 4 ))
frac=$(python3 -c "print(min(1.0, ${TARGET_PAIRS}/${total_pairs}))")
echo "Pool $POOL: $total_pairs raw pairs; subsampling fraction=$frac for ~${TARGET_PAIRS} raw pairs (pre-cleaning)"

echo "=== subsample raw reads (before gzip, before cleaning) ==="
seqkit sample -p "$frac" -s 100 "$WORK/${RUN}_1.fastq" -o "$WORK/${RUN}_sub_1.fastq.gz"
seqkit sample -p "$frac" -s 100 "$WORK/${RUN}_2.fastq" -o "$WORK/${RUN}_sub_2.fastq.gz"
rm -f "$WORK/${RUN}_1.fastq" "$WORK/${RUN}_2.fastq"

sub_raw_pairs=$(( $(zcat "$WORK/${RUN}_sub_1.fastq.gz" | wc -l) / 4 ))
echo "Raw subsample: $sub_raw_pairs pairs"

echo "=== bbduk: adapter + PhiX + quality/length trim ==="
BBMAP_RESOURCES=$(dirname "$(readlink -f "$(which bbduk.sh)")")/resources
T_AD0=$(date +%s)
bbduk.sh -Xmx28g threads=16 \
  in1="$WORK/${RUN}_sub_1.fastq.gz" in2="$WORK/${RUN}_sub_2.fastq.gz" \
  out1="$WORK/${RUN}_trimmed_1.fastq.gz" out2="$WORK/${RUN}_trimmed_2.fastq.gz" \
  ref="$BBMAP_RESOURCES/adapters.fa,$BBMAP_RESOURCES/phix174_ill.ref.fa.gz" \
  ktrim=r k=23 mink=11 hdist=1 tpe tbo \
  qtrim=rl trimq=10 minlen=50 \
  stats="$WORK/${RUN}_bbduk_adapter_stats.txt" \
  2> "$WORK/${RUN}_bbduk_adapter.log"
T_AD1=$(date +%s)
echo "adapter/PhiX/qual trim: $((T_AD1-T_AD0))s"

echo "=== bbduk: SILVA rRNA removal ==="
RRNA_REF="data/ref/SILVA_138.1_SSU_LSU_NR99.fasta.gz"
T_RR0=$(date +%s)
bbduk.sh -Xmx28g threads=16 \
  in1="$WORK/${RUN}_trimmed_1.fastq.gz" in2="$WORK/${RUN}_trimmed_2.fastq.gz" \
  out1="$WORK/${RUN}_clean_1.fastq.gz" out2="$WORK/${RUN}_clean_2.fastq.gz" \
  ref="$RRNA_REF" k=31 \
  stats="$WORK/${RUN}_bbduk_rrna_stats.txt" \
  2> "$WORK/${RUN}_bbduk_rrna.log"
T_RR1=$(date +%s)
echo "rRNA removal: $((T_RR1-T_RR0))s"

clean_pairs=$(( $(zcat "$WORK/${RUN}_clean_1.fastq.gz" | wc -l) / 4 ))
echo "Final clean subsample: $clean_pairs pairs"

echo "=== Trinity assembly ==="
T0=$(date +%s)
Trinity --seqType fq --max_memory 60G --CPU 16 \
  --left "$WORK/${RUN}_clean_1.fastq.gz" \
  --right "$WORK/${RUN}_clean_2.fastq.gz" \
  --output "$WORK/trinity_out" \
  --full_cleanup \
  2>&1 | tee logs/03_trinity_benchmark_run.log
T1=$(date +%s)
ELAPSED=$((T1-T0))
echo "Trinity wall time for $clean_pairs read pairs: ${ELAPSED}s"

seqkit stats "$WORK/trinity_out.Trinity.fasta" > "results/03_assembly_stats/benchmark_${POOL}_${clean_pairs}pairs_stats.tsv"
cat "results/03_assembly_stats/benchmark_${POOL}_${clean_pairs}pairs_stats.tsv"

TS=$(date -Iseconds)
{
  echo -e "${TS}\t03_assembly_benchmark\tTrinity\t$(Trinity --version 2>&1 | head -1)\tBenchmark: ${clean_pairs} clean read pairs (from ${sub_raw_pairs} raw subsample of ${POOL}/${RUN}, fixed /1 /2 naming) assembled in ${ELAPSED}s, 16 CPU / 60G mem cap\tNA"
} >> docs/run_manifest.tsv

echo "DONE sub_raw_pairs=$sub_raw_pairs clean_pairs=$clean_pairs trinity_elapsed=$ELAPSED prefetch=$((T_PF1-T_PF0))s fasterq_dump=$((T_FD1-T_FD0))s adapter_trim=$((T_AD1-T_AD0))s rrna_removal=$((T_RR1-T_RR0))s"
