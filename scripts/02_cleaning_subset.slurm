#!/bin/bash
#SBATCH --job-name=clean_subset
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=logs/02_cleaning_subset_%j.out
#SBATCH --error=logs/02_cleaning_subset_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

BBMAP_RESOURCES=$(dirname "$(readlink -f "$(which bbduk.sh)")")/resources
RRNA_REF="data/ref/SILVA_138.1_SSU_LSU_NR99.fasta.gz"

mkdir -p data/clean results/01_read_stats

echo "run,pool,stage,read_pairs" > results/01_read_stats/read_counts.csv

for pool in BCS7 BCS17 BCS15; do
  run=$(tail -n +2 config/subset_pools.tsv | awk -F'\t' -v p="$pool" '$4==p{print $1}')
  echo "=== $pool ($run) ==="
  indir="data/raw/$pool"
  outdir="data/clean/$pool"
  mkdir -p "$outdir"

  r1="$indir/${run}_1.fastq.gz"
  r2="$indir/${run}_2.fastq.gz"

  raw_pairs=$(( $(zcat "$r1" | wc -l) / 4 ))
  echo "${run},${pool},00_raw,${raw_pairs}" >> results/01_read_stats/read_counts.csv

  t0=$(date +%s)
  echo "--- $pool: adapter + PhiX + quality/length trim ---"
  bbduk.sh -Xmx28g threads=8 \
    in1="$r1" in2="$r2" \
    out1="$outdir/${run}_trimmed_1.fastq.gz" out2="$outdir/${run}_trimmed_2.fastq.gz" \
    ref="$BBMAP_RESOURCES/adapters.fa,$BBMAP_RESOURCES/phix174_ill.ref.fa.gz" \
    ktrim=r k=23 mink=11 hdist=1 tpe tbo \
    qtrim=rl trimq=10 minlen=50 \
    stats="$outdir/${run}_bbduk_adapter_stats.txt" \
    2> "$outdir/${run}_bbduk_adapter.log"
  t1=$(date +%s)
  echo "adapter/PhiX/qual step: $((t1-t0))s"

  trimmed_pairs=$(( $(zcat "$outdir/${run}_trimmed_1.fastq.gz" | wc -l) / 4 ))
  echo "${run},${pool},01_adapter_phix_qual,${trimmed_pairs}" >> results/01_read_stats/read_counts.csv

  echo "--- $pool: rRNA removal (SILVA) ---"
  bbduk.sh -Xmx28g threads=8 \
    in1="$outdir/${run}_trimmed_1.fastq.gz" in2="$outdir/${run}_trimmed_2.fastq.gz" \
    out1="$outdir/${run}_clean_1.fastq.gz" out2="$outdir/${run}_clean_2.fastq.gz" \
    ref="$RRNA_REF" k=31 \
    stats="$outdir/${run}_bbduk_rrna_stats.txt" \
    2> "$outdir/${run}_bbduk_rrna.log"
  t2=$(date +%s)
  echo "rRNA removal step: $((t2-t1))s"
  echo "$pool total cleaning time: $((t2-t0))s"

  clean_pairs=$(( $(zcat "$outdir/${run}_clean_1.fastq.gz" | wc -l) / 4 ))
  echo "${run},${pool},02_rrna_removed,${clean_pairs}" >> results/01_read_stats/read_counts.csv
done

seqkit stats data/clean/*/*_clean_*.fastq.gz > results/01_read_stats/02_clean_seqkit_stats.tsv

md5sum data/clean/*/*.fastq.gz >> results/MANIFEST.md5

TS=$(date -Iseconds)
echo -e "${TS}\t02_cleaning\tbbduk.sh\t$(bbduk.sh --version 2>&1 | grep -o 'BBTools version [0-9.]*' )\tStage 02 subset cleaning (adapter/PhiX/qual trim + SILVA rRNA removal, bbduk defaults) on 3 pools\tNA" >> docs/run_manifest.tsv

echo "DONE"
