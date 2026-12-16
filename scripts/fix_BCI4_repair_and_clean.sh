#!/bin/bash
#SBATCH --job-name=fix_BCI4
#SBATCH --account=introtogds
#SBATCH --partition=normal_q
#SBATCH --qos=owl_normal_short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=logs/fix_BCI4_%j.out
#SBATCH --error=logs/fix_BCI4_%j.err

set -euo pipefail
ROOT=/projects/intro2gds/I2GDS2026/Team4/vinny/metatranscriptomics
cd "$ROOT"

module load Miniconda3/25.11.1-1
source activate mycoviro

pool=BCI4
run=SRR11783505

echo "=== repair.sh: re-sync R1/R2 (fasterq-dump dropped 0-length reads asymmetrically) ==="
repair.sh -Xmx28g threads=8 \
  in1=data/raw/${pool}/${run}_1.fastq.gz in2=data/raw/${pool}/${run}_2.fastq.gz \
  out1=data/raw/${pool}/${run}_1.repaired.fastq.gz out2=data/raw/${pool}/${run}_2.repaired.fastq.gz \
  outs=data/raw/${pool}/${run}_singletons.fastq.gz \
  ow

echo "=== replacing raw files with repaired, synced versions ==="
mv data/raw/${pool}/${run}_1.fastq.gz data/raw/${pool}/${run}_1.unsynced.fastq.gz.bak
mv data/raw/${pool}/${run}_2.fastq.gz data/raw/${pool}/${run}_2.unsynced.fastq.gz.bak
mv data/raw/${pool}/${run}_1.repaired.fastq.gz data/raw/${pool}/${run}_1.fastq.gz
mv data/raw/${pool}/${run}_2.repaired.fastq.gz data/raw/${pool}/${run}_2.fastq.gz

BBMAP_RESOURCES=$(dirname "$(readlink -f "$(which bbduk.sh)")")/resources
RRNA_REF="data/ref/bcinerea_rrna_dedup.fasta"
outdir="data/clean/${pool}"

echo "=== Stage 02 adapter/PhiX/qual trim (repaired input) ==="
bbduk.sh -Xmx28g threads=8 \
  in1="data/raw/${pool}/${run}_1.fastq.gz" in2="data/raw/${pool}/${run}_2.fastq.gz" \
  out1="$outdir/${run}_trimmed_1.fastq.gz" out2="$outdir/${run}_trimmed_2.fastq.gz" \
  ref="$BBMAP_RESOURCES/adapters.fa,$BBMAP_RESOURCES/phix174_ill.ref.fa.gz" \
  ktrim=r k=23 mink=11 hdist=1 tpe tbo \
  qtrim=rl trimq=10 minlen=50 \
  stats="$outdir/${run}_bbduk_adapter_stats.txt" \
  2> "$outdir/${run}_bbduk_adapter.log"

echo "=== Stage 02 rRNA removal (B. cinerea-specific ref) ==="
bbduk.sh -Xmx28g threads=8 \
  in1="$outdir/${run}_trimmed_1.fastq.gz" in2="$outdir/${run}_trimmed_2.fastq.gz" \
  out1="$outdir/${run}_clean_1.fastq.gz" out2="$outdir/${run}_clean_2.fastq.gz" \
  ref="$RRNA_REF" k=31 \
  stats="$outdir/${run}_bbduk_rrna_stats.txt" \
  2> "$outdir/${run}_bbduk_rrna.log"

echo "DONE pool=$pool run=$run"

TS=$(date -Iseconds)
echo -e "${TS}\tfix_BCI4\tbbduk.sh+repair.sh\tBBTools 40.05\tFixed BCI4/SRR11783505: fasterq-dump had dropped 0-length reads asymmetrically between R1/R2 (7,468,790 reads missing from R1 only), repaired via BBTools repair.sh then re-ran Stage 02 cleaning\tNA" >> docs/run_manifest.tsv
