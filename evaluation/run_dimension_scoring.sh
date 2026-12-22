#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python evaluator_dimension.py eval --data ../dataset/annotations.jsonl \
    --generated generated --models gptimage15 --prompt-types conceptual \
    --judge qwen3.5 --output-dir eval_dimension_results "$@"
