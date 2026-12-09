# Kaggle training run

1. Open `finetune_qwen35_08b.ipynb` in Kaggle.
2. Set Accelerator to **GPU T4 x2** and Internet to **On**.
3. Ensure the notebook is saved and visible to the hackathon organizers.
4. Run all cells. The notebook clones this repository's `hackathon/ai-tutor-core` branch, trains the required Qwen3.5-0.8B model with FP16 LoRA using only `data/train.csv`, evaluates on the untouched `data/check.csv`, and exports `submission/model.gguf` plus `submission/BENCH_REPORT.md` to Kaggle Output.
5. Review the loss and benchmark report. Download `model.gguf` and attach it to a GitHub Release. Do not commit the GGUF into git.
6. The preliminary benchmark runs on Kaggle GPU. The official performance requirement must still be verified in Docker under 4 CPU / 8 GB RAM / no network.

The notebook is committed as reproducible training code, not as proof of a completed training run. No model weights or measured results are included in this repository yet.
