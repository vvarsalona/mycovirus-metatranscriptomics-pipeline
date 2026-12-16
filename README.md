# Mycovirus Metatranscriptomics Pipeline

A Slurm/HPC pipeline that identifies and characterizes mycoviruses from fungal metatranscriptomic
(RNA-seq) data. It reproduces, as closely as practical, the mycovirus-discovery approach of
[Ruiz-Padilla et al. 2021, *mBio* 12:e03705-20](https://doi.org/10.1128/mBio.03705-20) — originally
run on 29 pooled *Botrytis cinerea* RNA-seq libraries — and adds an independent host-prediction layer
with [VHAMSTeR](https://github.com/susiegriggo/VHAMSTeR) (Grigson, Neri & Roux 2026) to sanity-check
the recovered viruses against their known fungal host.

Built on Virginia Tech's ARC "Owl" cluster for the VT I2GDS2026 course project (Team 4).

## Overview

Starting from raw paired-end RNA-seq reads (SRA/ENA), the pipeline:

1. Downloads and quality-trims reads per sample pool.
2. Assembles each pool *de novo* with Trinity (no reference genome required — this is what lets it
   catch novel/divergent viruses).
3. Screens assembled contigs for viral origin (BLASTn + DIAMOND blastx vs. NCBI nr).
4. Dereplicates and curates candidate viral contigs into one representative sequence per virus
   (handling multi-segment genomes).
5. Maps reads back to the curated viruses to get per-pool abundance and presence/absence.
6. Builds RdRp-based phylogenies to classify each virus into a family/clade.
7. Runs VHAMSTeR, a genomic-language-model host classifier, on the curated sequences as an
   independent check that predicted host (fungi) matches the known biology.
8. Integrates everything into one master table plus figures and a final report.

On the full 29-pool dataset this run recovered **91 viruses (106 segments)**, closely matching the
source paper's 92/109 — see [`docs/report.md`](docs/report.md) for the full results and
[`docs/deviations.md`](docs/deviations.md) for every methodological deviation.

## Pipeline flowchart

```mermaid
flowchart TD
    A["Stage 00\nEnvironment setup\nconda envs, directory layout"] --> B
    B["Stage 01\nDownload reads\nSRA/ENA -> FASTQ, per pool"] --> C
    C["Stage 02\nRead cleaning\nBBTools: adapters, PhiX, rRNA"] --> D
    D["Stage 03\nDe novo assembly\nTrinity, one Slurm job per pool"] --> E
    E["Stage 04\nViral contig ID\nBLASTn + DIAMOND blastx vs nr"] --> F
    F["Stage 05\nDereplication and curation\nmmseqs2 cluster, ORF predict,\ncross-pool + multi-segment grouping"] --> G
    F --> H
    G["Stage 06\nAbundance\nbwa mem mapping, presence/absence,\nbubble-chart figures"] --> I
    H["Stage 07\nPhylogeny\nRdRp extraction, MAFFT, IQ-TREE"] --> I
    I["Stage 08\nVHAMSTeR host prediction\n5-fold ensemble classifier"] --> J
    J["Stage 09\nIntegration\nmaster_table.tsv + report.md + figures"]

    style A fill:#e8e8e8,stroke:#888
    style J fill:#d4edda,stroke:#28a745
```

## Directory layout

```
.
├── CLAUDE.md          # Full project brief: goals, rules, expected values, stage-by-stage spec
├── config/             # Sample/pool manifests, cluster paths, reference accession lists
├── envs/               # Pinned conda environment (envs/mycoviro.yml)
├── scripts/            # One numbered script per pipeline stage (NN_stage_name.slurm|.py)
├── docs/                # Run manifest, per-stage reports, deviations log, final report
└── .gitignore
```

The following are **not** tracked in this repo (produced on the cluster at run time, too large for
git — hundreds of GB to low-TB):

| Local path (on ARC) | Contents |
|---|---|
| `data/` | Raw FASTQ, reference databases, paper supplements |
| `work/` | Per-stage intermediate files |
| `results/` | Final tables, figures, phylogenies, VHAMSTeR calls (`MANIFEST.md5` tracks checksums) |
| `logs/` | Slurm job stdout/stderr |

## Requirements

- Access to a Slurm HPC cluster with a CPU partition (GPU optional, used only by VHAMSTeR if available).
- `conda`/`mamba`.
- Internet access from a login/data-transfer node (to fetch SRA reads, NCBI nr, VHAMSTeR models).
- A HuggingFace account + accepted license for VHAMSTeR's NTv3 base model, if running Stage 08.

## Setup

```bash
git clone <this-repo-url>
cd mycovirus-metatranscriptomics-pipeline

# Pipeline environment (sra-tools, bbtools, trinity, blast, diamond, bwa, samtools,
# mmseqs2, mafft, iqtree, python/pandas/biopython, ...)
mamba env create -f envs/mycoviro.yml
conda activate mycoviro

# VHAMSTeR (Stage 08 only) — separate env due to PyTorch/CUDA pins
mamba create -n vhamster -c conda-forge -c bioconda vhamster
conda activate vhamster
export HF_TOKEN=...                 # after accepting the NTv3 license on HuggingFace
vhamster-install-models -o <path-to-model-dir>
```

Fill in cluster-specific values once in `config/paths.env` (Slurm account, partitions, project/scratch
roots) and build `config/pools.tsv` (SRA run → BioSample → pool name) for your own dataset if not
reusing the one in this repo.

## Running the pipeline

Scripts are numbered in execution order and submitted individually via `sbatch` (or run directly for
plain Python post-processing steps) — each stage depends on the previous one's output and is meant to
be reviewed before moving on:

```bash
sbatch scripts/00_setup_envs.slurm
sbatch scripts/real_01_download.slurm
sbatch scripts/real_02_clean.slurm
sbatch scripts/real_03_trinity.slurm              # one array job per pool
sbatch scripts/real_04_viral_id.slurm
sbatch scripts/real_04b_download_nr.slurm
sbatch scripts/real_04c_diamond_makedb.slurm
sbatch scripts/real_04e_diamond_blastx.slurm
sbatch scripts/real_05a_merge_candidates.slurm
sbatch scripts/real_05b_dereplicate.slurm
sbatch scripts/real_05c_orf_predict.slurm
sbatch scripts/real_05e_crosspool_cluster.slurm
sbatch scripts/real_05g_host_filter.slurm
sbatch scripts/real_05i_reference_anchored_regroup.slurm
sbatch scripts/real_05k_segment_pairing.slurm
sbatch scripts/real_06a_bwa_index.slurm
sbatch scripts/real_06b_bwa_map.slurm
sbatch scripts/real_06c_aggregate_and_plot.slurm
sbatch scripts/real_07e_align_tree.slurm
sbatch scripts/08e_smoke_test.slurm               # verify VHAMSTeR install before the real run
sbatch scripts/08f_run_vhamster.slurm
python scripts/09a_build_master_table.py
python scripts/09b_render_trees.py
```

Each stage:
- Writes logs to `logs/<stage>_<jobid>.out/.err`.
- Appends tool versions and parameters to `docs/run_manifest.tsv`.
- Is idempotent — re-running a stage skips work whose output already exists and checksums.

See `CLAUDE.md` §6 for the full per-stage specification (inputs, parameters, and the sanity-check
values each stage should reproduce), and `docs/STAGE*.md` for what actually happened at each stage
on this run.

## Results

Full writeup in [`docs/report.md`](docs/report.md), including a stage-by-stage methods table, a
reproduction-fidelity comparison against the source paper, the VHAMSTeR host-concordance analysis, and
limitations. Summary:

- **91 viruses / 106 virus+segment sequences** recovered across 29 pools, vs. the paper's 92/109.
- Genome-type breakdown and geographic split (Spain/Italy) closely match the paper.
- VHAMSTeR calls the correct domain (Eukaryote) for ~99% of sequences; fine-grained "fungi" host-class
  accuracy is strong for most genome architectures but drops for ssDNA and a few ssRNA clades — a
  reproducible pattern, not pipeline noise (see `docs/STAGE08_vhamster_2026-12-02.md`).

## Reference

> Ruiz-Padilla A, Rodríguez-Romero J, Gómez-Cid I, Pacifico D, Ayllón MA. 2021. Novel mycoviruses
> discovered in the mycovirome of a necrotrophic fungus. *mBio* 12:e03705-20.
> https://doi.org/10.1128/mBio.03705-20
