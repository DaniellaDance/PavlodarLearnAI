# Kaggle training run

**Published Kaggle notebook:** https://www.kaggle.com/code/daniellaflores/notebookdbcebc8c8c/notebook

The notebook `finetune_qwen35_08b.ipynb` is the reproducible training workflow for the required `Qwen/Qwen3.5-0.8B` base model.

## Recorded training/export run
- Accelerator used: one NVIDIA Tesla T4.
- Fine-tuning: LoRA, 3 epochs, 357 steps.
- Training loss/validation metric recorded in the exported run: validation loss 0.020367.
- LoRA adapter was merged into the base model.
- Export: GGUF Q8_0 using llama.cpp b13075.
- Published artifact: [model.gguf — GitHub Release v1.00](https://github.com/DaniellaDance/PavlodarLearnAI/releases/download/v1.00/model.gguf).
- Release asset SHA-256: `bf71c40dca6f6a17d119b1f47f11566ee567c4a8cbdc7dbb9b5893d49c6e75c3` (matches the recorded Kaggle export checksum).

## Preliminary evaluation
The saved Kaggle GPU/HF evaluation covered 100 rows from `data/check.csv`:
- JSON validity: 100%.
- Language correctness: 100%.
- Answer leakage: 1% (one case; target is zero).
- Mean latency: 6.39 seconds; p95: 8.82 seconds.

These are preliminary GPU/HF results. They do **not** establish that the published GGUF has passed the official CPU Docker benchmark.

## Reproduction
1. Open the published notebook in Kaggle.
2. Set Accelerator to GPU and Internet to On.
3. Make the notebook accessible to the hackathon organizers.
4. Run all cells and verify the generated GGUF and benchmark output.
5. Keep the exported `model.gguf` identical to the file attached to Release v1.00.

## Remaining acceptance test
Run the final GGUF through the project Docker image under the hackathon limits: 4 CPU, 8 GB RAM, no network. Confirm model loading, full `data/check.csv` benchmark, JSON validity, zero answer leakage, language correctness, and latency. Do not present the preliminary Kaggle GPU/HF results as this CPU/Docker acceptance test.
