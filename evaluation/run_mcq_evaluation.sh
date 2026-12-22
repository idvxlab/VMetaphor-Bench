#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python evaluator_mcq.py rubrics --rubrics ../dataset/MCQ.json \
    --generated generated --models gptimage15 --prompt-types conceptual \
    --judge qwen3.5 --output-dir eval_mcq_results "$@"
