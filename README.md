<div align="center">

# VMetaphor-Bench

**Blending Concepts: Benchmarking Visual Metaphor Generation in Text-to-Image Models**

**ICLR 2027**

Chuer Chen · Zichen Wang · Yi He · Zhengxi Yu · Nan Cao

[📄 Paper](https://arxiv.org/abs/2609.02502)

</div>

VMetaphor-Bench measures how well text-to-image models express a visual metaphor. For each of 1,500 examples, a generator receives either a conceptual brief or a concrete visual description. The benchmark evaluates the resulting images with 9,594 multiple-choice questions and three perceptual ratings.

![Thematic categories, visual metaphor structures and selected model results](imgs/overview.png)

*The overview shows the 11 models in the arXiv preprint. The [ICLR leaderboard](#leaderboard) also includes SDXL Base, bringing the total to 12.*

## Quick start

Run commands from the repository root with Python 3.10 or later. To evaluate images you already have, install the evaluation client and point it at a vision judge.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The default judge is **Qwen3.5-27B**. If you need a server, run the following in a separate GPU environment with [vLLM](https://huggingface.co/Qwen/Qwen3.5-27B) installed.

```bash
vllm serve Qwen/Qwen3.5-27B --served-model-name Qwen3.5-27B --port 8100
```

For an existing endpoint, set `VLM_API_BASE`, `VLM_MODEL` and optionally `VLM_API_KEY`. The defaults are `http://localhost:8100/v1` and `Qwen3.5-27B`. [GPT-5.4 and custom judges](#other-judges) are also supported.

To try five samples, [generate images with your own model](#evaluate-your-own-model) or use the [included generators](#optional-image-generation). Place the first five conceptual outputs under `generated/my_model/conceptual_prompt/`. The first command checks your files offline. The second evaluates them.

```bash
python evaluation/evaluate.py --model my_model --limit 5 --check-only
python evaluation/evaluate.py --model my_model --limit 5
```

A complete five-image run makes 15 judge requests before retries. The summary appears in the terminal and in `results/first-5/summary/qwen3.5/my_model/conceptual.csv`.

## Evaluate your own model

### 1. Prepare prompts

Read [dataset/annotations.jsonl](dataset/annotations.jsonl) in file order. The main comparison uses **conceptual** prompts. They give the two domains, imply the visual structure and state the intended meaning. The **descriptive** setting specifies the visual realization. Append the style suffix in both settings.

```python
import json
from pathlib import Path

def generation_inputs(model, setting="conceptual"):
    folder = Path("generated") / model / f"{setting}_prompt"
    folder.mkdir(parents=True, exist_ok=True)
    with open("dataset/annotations.jsonl", encoding="utf-8") as stream:
        for line in stream:
            sample = json.loads(line)
            fields = sample["prompts"]
            prompt = fields[f"{setting}_prompt"] + "\n\nStyle: " + fields["style_suffix"]
            yield prompt, folder / (sample["pin_id"] + ".png")

# Pass each prompt to your image generator and save its output at the given path.
for prompt, path in generation_inputs("my_model"):
    print(path, prompt)
    break
```

Keep IDs as strings. The [dataset guide](dataset/README.md) describes the annotations and question format. Reference images are optional for browsing and are unnecessary for evaluation.

### 2. Save one image per ID and setting

```text
generated/
└── my_model/
    ├── conceptual_prompt/
    │   ├── 100345897942624224.png
    │   ├── 100416266687290767.png
    │   └── ...
    └── descriptive_prompt/
        ├── 100345897942624224.png
        ├── 100416266687290767.png
        └── ...
```

PNG, JPEG and WebP are supported. Each ID must have a single file per setting. The folder name identifies the generator, so you can evaluate any model without registering it in Python.

### 3. Run the benchmark

```bash
# Main comparison, all 1,500 conceptual prompts
python evaluation/evaluate.py --model my_model

# Evaluate both settings and report a separate row for each
python evaluation/evaluate.py --model my_model --generated ./generated \
    --prompt-types conceptual descriptive --judge qwen3.5 --output-dir results
```

| Option | Behavior |
| --- | --- |
| `--generated` | Parent directory containing model folders. Defaults to `generated`. |
| `--check-only` | Check file names, duplicates, readability and coverage without contacting the judge. |
| `--limit N` | Select the first N annotation IDs, counting missing files toward expected coverage. |
| `--retries N` | Retry incomplete judge responses up to N times, retaining parsed answers. Defaults to 2. |
| `--output-dir` | Results root. Use a separate directory for each independent experiment. |

### 4. Read the results

For a full conceptual run with the default judge, the following paths are relative to `results/full/`.

| File | Contents |
| --- | --- |
| `summary/qwen3.5/my_model/conceptual.csv` | Scores, judge, generator, setting and coverage |
| `summary/qwen3.5/my_model/conceptual_coverage.json` | Missing IDs, unreadable files and unknown filenames |
| `mcq/qwen3.5/my_model/conceptual_prompt_both.json` | Per-question predictions, answer keys and correctness |
| `dimension/qwen3.5/my_model/conceptual_prompt.json` | Per-image efficacy, logic and harmony ratings |

The combined command writes `conceptual_descriptive.csv`. Limited runs use `results/first-N/`. A row marked `subset` covers the requested subset. A row marked `partial` has missing images or judgments. Check the counts before comparing scores. Exit code 2 indicates incomplete coverage or invalid arguments.

Rerun the same command to resume. Per-image checkpoints in `.checkpoints/` are reused when the image, corresponding dataset entry and judge configuration match. Changing an image triggers fresh scoring for that ID. Use another output directory when switching servers behind the same model name.

## Other judges

GPT-5.4 uses the API configuration below. You can override the snapshot with `GPT_JUDGE_MODEL`. The client also reads `OPENAI_API_KEY`.

```bash
export API_BASE="https://api.openai.com/v1"
export API_KEY="your-api-key"
python evaluation/evaluate.py --model my_model --judge gpt5.4 --limit 5
```

For a custom vision model, use an OpenAI-compatible Chat Completions endpoint that accepts data URLs. Configure `CUSTOM_API_KEY` when the endpoint requires authentication.

```bash
export CUSTOM_API_BASE="http://localhost:8000/v1"
export CUSTOM_MODEL="your-vision-model"
python evaluation/evaluate.py --model my_model --judge custom --limit 5
```

## Optional image generation

Two examples show how to supply images to the evaluator. For GPT Image 1.5, configure the API variables above. The model name can be overridden with `GPT_IMAGE_MODEL`.

```bash
python evaluation/generate_images.py --data dataset/annotations.jsonl \
    --model gptimage15 --prompt-types conceptual --limit 5
python evaluation/evaluate.py --model gptimage15 --limit 5
```

For FLUX.1-dev, install the generation dependencies in a GPU environment with access to the checkpoint. The default is `black-forest-labs/FLUX.1-dev`. Pass `--model-path /path/to/checkpoint` for local weights.

```bash
python -m pip install -r requirements-generation.txt
python evaluation/generate_images.py --data dataset/annotations.jsonl \
    --model flux1 --prompt-types conceptual descriptive --limit 5
python evaluation/evaluate.py --model flux1 --prompt-types conceptual descriptive --limit 5
```

Add `--dry-run` to preview paths without loading model weights or making API calls. Existing files are skipped. Use a fresh image directory when changing generation settings.

## Evaluation protocol

- **MCQ accuracy (%)**. The first call asks about target and source domains (L1), visual structure (L2) and meaning (L3). A separate call supplies the two domains for element mapping (L4). Each level and the MCQ overall use question-level micro-averaging over valid answers. L4 measures annotated correspondences. A valid alternative realization can miss those correspondences.
- **Dimension scores (1–5)**. The judge receives the image and reference annotation and rates metaphoric efficacy, metaphor logic and perceptual harmony. Efficacy is a reference-informed assessment. The overall score averages valid ratings across the three dimensions.
- **Standard judge**. Qwen3.5-27B uses temperature 0.6, top-p 0.95, top-k 20, up to 1,024 output tokens and thinking disabled. The two prompt settings are scored separately.

For separate runs, use `evaluation/evaluator_mcq.py rubrics --help` and `evaluation/evaluator_dimension.py eval --help` with Python. You can also recompute the scores from saved outputs.

```bash
python evaluation/score_mcq.py --results-dir results/full/mcq --csv mcq.csv
python evaluation/score_dimension.py --results-dir results/full/dimension --csv dimensions.csv
```

## Leaderboard

Results from Tables 2 and 8 of the accepted ICLR 2027 paper, with Qwen3.5-27B as judge. Rows are ordered by MCQ Overall. Domain through MCQ Overall are percentages. The last four columns use a 1–5 scale. See the [release notes](dataset/README.md#release-notes) for annotation corrections.

### Conceptual prompts

| Model | Domain | Structure | Meaning | Mapping | MCQ Overall | Efficacy | Logic | Harmony | Dim Overall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT Image 1.5 | 93.6 | 78.1 | 97.6 | 76.5 | 85.4 | 4.27 | 4.23 | 4.38 | 4.30 |
| Nano Banana 2 | 93.0 | 76.3 | 98.5 | 75.9 | 84.8 | 4.05 | 4.08 | 4.21 | 4.11 |
| Seedream 5.0 Lite | 90.6 | 65.6 | 96.0 | 66.5 | 78.5 | 3.78 | 3.74 | 4.08 | 3.86 |
| FLUX.2-dev | 88.6 | 63.7 | 92.1 | 63.9 | 76.0 | 3.48 | 3.46 | 3.93 | 3.62 |
| Qwen-Image | 87.3 | 66.1 | 90.5 | 61.7 | 74.9 | 3.39 | 3.31 | 3.84 | 3.52 |
| Janus-Pro | 83.4 | 59.1 | 89.1 | 63.2 | 73.0 | 2.90 | 3.02 | 3.43 | 3.12 |
| Z-Image | 84.3 | 59.6 | 89.5 | 60.8 | 72.4 | 2.93 | 3.03 | 3.67 | 3.21 |
| SD 3.5 Large | 83.0 | 60.1 | 85.7 | 58.9 | 70.8 | 2.99 | 3.01 | 3.75 | 3.25 |
| FLUX.1-dev | 82.3 | 54.9 | 85.6 | 55.2 | 68.4 | 2.90 | 2.87 | 3.82 | 3.19 |
| Bagel | 79.8 | 54.8 | 84.2 | 54.2 | 67.0 | 2.69 | 2.72 | 3.56 | 2.99 |
| SDXL Base | 74.1 | 48.2 | 77.3 | 52.3 | 62.4 | 2.24 | 2.38 | 3.41 | 2.68 |
| OmniGen2 | 74.8 | 48.1 | 77.1 | 49.1 | 61.4 | 2.33 | 2.44 | 3.45 | 2.74 |

<details>
<summary>Descriptive prompts</summary>

| Model | Domain | Structure | Meaning | Mapping | MCQ Overall | Efficacy | Logic | Harmony | Dim Overall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nano Banana 2 | 90.8 | 73.6 | 97.1 | 91.2 | 89.2 | 4.06 | 4.21 | 4.28 | 4.18 |
| GPT Image 1.5 | 89.6 | 72.9 | 96.6 | 90.6 | 88.5 | 4.12 | 4.24 | 4.34 | 4.24 |
| FLUX.2-dev | 89.4 | 70.3 | 96.4 | 88.9 | 87.3 | 4.00 | 4.09 | 4.18 | 4.09 |
| Qwen-Image | 88.6 | 70.9 | 95.9 | 88.5 | 87.0 | 3.98 | 4.03 | 4.08 | 4.03 |
| Seedream 5.0 Lite | 89.3 | 69.2 | 96.5 | 87.4 | 86.6 | 4.02 | 4.14 | 4.27 | 4.15 |
| Z-Image | 87.9 | 67.7 | 96.4 | 87.5 | 85.9 | 3.76 | 3.90 | 4.04 | 3.90 |
| Janus-Pro | 84.0 | 65.9 | 94.9 | 79.1 | 81.0 | 3.31 | 3.52 | 3.62 | 3.48 |
| FLUX.1-dev | 83.8 | 64.1 | 93.5 | 79.6 | 80.7 | 3.45 | 3.55 | 3.97 | 3.66 |
| Bagel | 83.2 | 62.7 | 92.6 | 76.8 | 79.1 | 3.28 | 3.36 | 3.77 | 3.47 |
| SD 3.5 Large | 83.0 | 62.3 | 93.4 | 76.0 | 78.8 | 3.36 | 3.45 | 3.82 | 3.54 |
| OmniGen2 | 82.6 | 59.9 | 93.2 | 75.3 | 78.0 | 3.07 | 3.26 | 3.71 | 3.35 |
| SDXL Base | 68.3 | 51.0 | 79.0 | 55.0 | 62.3 | 2.16 | 2.34 | 3.27 | 2.59 |

</details>

## Citation

If you use VMetaphor-Bench, please cite our paper.

```bibtex
@inproceedings{chen2027blending,
  title     = {Blending Concepts: Benchmarking Visual Metaphor Generation in Text-to-Image Models},
  author    = {Chen, Chuer and Wang, Zichen and He, Yi and Yu, Zhengxi and Cao, Nan},
  booktitle = {International Conference on Learning Representations},
  year      = {2027},
  url       = {https://arxiv.org/abs/2609.02502}
}
```

## License

The code is released under the [MIT License](LICENSE). The annotations and prompts are released under [CC BY 4.0](dataset/LICENSE). The original images belong to their respective rights holders.
