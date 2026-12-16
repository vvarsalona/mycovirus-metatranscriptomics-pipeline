#!/bin/bash
#SBATCH --job-name=rebuild_rrna_ref
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --output=logs/02b_rebuild_rrna_ref_%j.out
#SBATCH --error=logs/02b_rebuild_rrna_ref_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

RAW_REF="data/ref/SILVA_138.1_SSU_LSU_NR99.fasta.gz"
DEDUP_REF="data/ref/SILVA_138.1_SSU_LSU_NR99_dedup.fasta.gz"
MASKED_REF="data/ref/SILVA_138.1_SSU_LSU_NR99_dedup_masked.fasta.gz"

echo "=== dereplicate (aggressive, following BBTools' own makeRiboKmers.sh recipe: s=5 e=2) ==="
T0=$(date +%s)
dedupe.sh -Xmx56g in="$RAW_REF" out="$DEDUP_REF" s=5 e=2 ordered ow
T1=$(date +%s)
echo "dedupe: $((T1-T0))s"
echo "raw seqs:   $(zcat "$RAW_REF" | grep -c '^>')"
echo "dedup seqs: $(zcat "$DEDUP_REF" | grep -c '^>')"

echo "=== entropy-mask low-complexity regions ==="
bbduk.sh -Xmx8g in="$DEDUP_REF" out="$MASKED_REF" entropy=0.6 entropyk=4 entropywindow=24 maskentropy ordered ow
T2=$(date +%s)
echo "entropy-mask: $((T2-T1))s"

echo "=== re-test rRNA removal on existing BCS17 trimmed reads with OLD (raw SILVA) vs NEW (dedup+masked) ref ==="
for pool in BCS17 BCS7 BCS15; do
  run=$(tail -n +2 config/subset_pools.tsv | awk -F'\t' -v p="$pool" '$4==p{print $1}')
  echo "--- $pool ($run): NEW ref ---"
  bbduk.sh -Xmx28g threads=8 \
    in1="data/clean/${pool}/${run}_trimmed_1.fastq.gz" in2="data/clean/${pool}/${run}_trimmed_2.fastq.gz" \
    out1="work/${run}_clean_v2_1.fastq.gz" out2="work/${run}_clean_v2_2.fastq.gz" \
    ref="$MASKED_REF" k=31 \
    stats="results/01_read_stats/${run}_bbduk_rrna_v2_stats.txt" \
    2> "logs/${run}_bbduk_rrna_v2.log"
  head -15 "results/01_read_stats/${run}_bbduk_rrna_v2_stats.txt"
  clean_pairs=$(( $(zcat "work/${run}_clean_v2_1.fastq.gz" | wc -l) / 4 ))
  echo "$pool NEW-ref clean pairs: $clean_pairs"
done

TS=$(date -Iseconds)
echo -e "${TS}\t02b_rrna_ref_rebuild\tbbduk.sh+dedupe.sh\tBBTools 40.05\tRebuilt rRNA reference via BBTools' own dedupe+entropy-mask recipe (following makeRiboKmers.sh, minus expensive synthetic-read completeness testing), to correct SILVA redundancy bias; re-tested on BCS7/BCS15/BCS17 trimmed reads\tNA" >> docs/run_manifest.tsv

echo "DONE"
