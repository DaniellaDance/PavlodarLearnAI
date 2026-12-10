# Kaggle training run

**Published Kaggle notebook:** https://www.kaggle.com/code/daniellaflores/notebookdbcebc8c8c/notebook

The notebook `finetune_qwen35_08b.ipynb` is the reproducible training workflow for the `Qwen/Qwen3.5-0.8B` base model. The recorded fine-tuning and GGUF export have already been completed; rerunning training is not required just to use the published model.

## Recorded training/export run
- Accelerator used: one NVIDIA Tesla T4.
- Fine-tuning: LoRA, 3 epochs, 357 steps.
- Recorded validation loss: 0.020367.
- LoRA adapter was merged into the base model.
- Export: GGUF Q8_0 using llama.cpp b13075.
- Published artifact: [model.gguf — GitHub Release v1.00](https://github.com/DaniellaDance/PavlodarLearnAI/releases/download/v1.00/model.gguf).
- Release asset SHA-256: `bf71c40dca6f6a17d119b1f47f11566ee567c4a8cbdc7dbb9b5893d49c6e75c3`.

## Preliminary Kaggle GPU/HF evaluation
The saved Kaggle GPU/HF evaluation covered 100 rows from `data/check.csv`:
- JSON validity: 100%.
- Language correctness: 100%.
- Answer leakage: 1% (one case).
- Mean latency: 6.39 seconds; p95: 8.82 seconds.

These are preliminary GPU/HF results and must be kept distinct from the CPU Docker benchmark below.

## Full CPU Docker benchmark
The published GGUF was subsequently tested in the project Docker environment using all 100 rows of `data/check.csv`, with network access disabled and 4 CPU:
- JSON validity: 99.0%.
- Language correctness: 99.0%.
- Answer leakage: 0.0%.
- Mean latency: 4.17 seconds; p95: 5.76 seconds.

All overall benchmark thresholds recorded in `BENCH_REPORT.md` passed. Chemistry is a known area for improvement: its JSON/language metric was 96.9%. The detailed report identifies the exact tested commit and GitHub Actions run [#104](https://github.com/DaniellaDance/PavlodarLearnAI/actions/runs/48455384052). These metrics apply to that tested commit; later code changes require a new benchmark before claiming they were tested.

## Reproduction
To reproduce the training/export workflow, open the published notebook in Kaggle, select a GPU accelerator and enable Internet, then run all cells. Verify the resulting GGUF checksum against the published Release asset before treating it as the same model. This is a reproducibility procedure, not a required retraining step for ordinary project use.
