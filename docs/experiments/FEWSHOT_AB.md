# Few-shot A/B benchmark

Isolated experiment only. This branch preserves the historical `FEWSHOT_K=2` configuration from commit `5f1f1e1dcbd11df765f7fc3fd5e9f80b5d08a671`.

The GitHub Actions workflow runs the same strict 100-row GGUF benchmark against `data/check.csv`. Compare this result with the paired `FEWSHOT_K=0` experiment using identical model, dataset, runtime limits, and workflow.

No production branch is changed by this experiment. Do not merge without manual review of answer quality across mathematics, physics, chemistry, and informatics in Russian and Kazakh.
