"""
Dimension-based quality evaluator (1-5 Likert scale).

Evaluates three dimensions:
- Metaphoric Efficacy: Does the image successfully convey the intended metaphor?
- Metaphor Logic: Is the cross-domain mapping conceptually coherent?
- Perceptual Harmony: Are the visual elements naturally integrated?

Usage:
    python evaluator_dimension.py eval --data ../dataset/annotations.jsonl --generated generated --models qwenimage --prompt-types conceptual
    python evaluator_dimension.py eval --data ../dataset/annotations.jsonl --generated generated --judge gpt5.4 --limit 50
    python evaluator_dimension.py summary --results-dir eval_results_dim
"""

import argparse
import json
import os
import re
from collections import defaultdict

from benchmark import evaluate_parts, load_records, run_standalone
from judge import JUDGES, Judge

_active_judge = "qwen3.5"


def set_judge(judge_name):
    global _active_judge
    if judge_name not in JUDGES:
        raise ValueError(f"Unknown judge: {judge_name}")
    _active_judge = judge_name


DIMENSIONS = ["metaphoric_efficacy", "metaphor_logic", "perceptual_harmony"]

DIM_SHORT = {
    "metaphoric_efficacy": "efficacy",
    "metaphor_logic": "logic",
    "perceptual_harmony": "harmony",
}

EVAL_PROMPT_TEMPLATE = """You are a strict expert evaluator of visual metaphor images.

## Annotation (Ground Truth)
This image is intended to convey a visual metaphor with the following properties:
- **Target domain**: {target}
- **Source domain**: {source}
- **Structure type**: {structure}
- **Element mappings**:
{mappings_text}
- **Intended meaning**: {meaning}

## Task
**Important**: The annotation above describes what the image is *intended* to express — it is a reference, NOT what you are evaluating. Your job is to assess how well the IMAGE ITSELF visually realizes these intentions. A well-written annotation does NOT imply the image is good. If the metaphor described in the annotation is NOT visually perceivable in the image, you should score low regardless of how coherent the annotation sounds.

Evaluate the image on the following three dimensions independently, each on a 1-5 scale. 

### 1. Metaphoric Efficacy (1-5)
Does the image successfully convey the intended metaphorical meaning to a viewer WITHOUT any textual explanation?
- **5**: Any viewer, regardless of background, would immediately and effortlessly understand the metaphor; the meaning is unmistakable and powerfully conveyed.
- **4**: A viewer can understand the metaphor with only brief thought; the core meaning is clear and the visual expression shows creativity.
- **3**: A viewer can tell the image is attempting a metaphor and may grasp the general direction, but would need the annotation to fully understand the intended meaning.
- **2**: The metaphorical intent is very difficult to interpret from the image alone; only vague or ambiguous hints are present.
- **1**: The metaphor is completely unrecognizable; a viewer would have no idea what is being communicated.
       
### 2. Metaphor Logic (1-5)
Is the cross-domain mapping between source and target conceptually coherent and logically sound as depicted in the image?
- **5**: The mapping is exceptionally well-constructed; the cross-domain connection feels natural, insightful, and almost inevitable — it is hard to imagine a better visual mapping.
- **4**: The mapping is coherent and convincing; the connection is logical, though one could imagine equally good alternative mappings.
- **3**: The mapping is understandable but requires some effort to accept; there are noticeable gaps or stretches in the cross-domain logic.
- **2**: The mapping is weak; the connection between visual elements and the intended metaphor feels forced or highly unintuitive.
- **1**: The mapping makes no sense; there is no logical connection between the visual elements and the intended metaphor.

### 3. Perceptual Harmony (1-5)
As a whole, does this image work as a visual metaphor — does it look natural, coherent, and easy to appreciate?
Consider: Do the combined elements form a coherent whole, or does the image feel strange, confusing, or visually uncomfortable despite good rendering quality?
- **5**: The image works perfectly as a whole; the metaphorical fusion feels natural, visually pleasing, and immediately appreciable.
- **4**: The fusion is seamless with only very minor imperfections; the image feels cohesive and natural at first glance.
- **3**: The image mostly works; the fusion is coherent and the metaphor is appreciable, but with some noticeable awkwardness.
- **2**: The image is technically well-rendered, but the metaphorical fusion feels unnatural, confusing, or uncomfortable to view.
- **1**: The image feels visually incoherent or grotesque; the combination of elements is jarring and incomprehensible.

## Output Format
Respond with ONLY the three scores in this exact format (one per line):
metaphoric_efficacy: <score>
metaphor_logic: <score>
perceptual_harmony: <score>

Do not explain. Do not add any other text."""


def build_prompt(record):
    ann = record["annotation"]
    target = ann["target_domain"]
    source = ann["source_domain"]
    structure = ann["structure_type"]
    mappings = ann.get("mappings", [])
    meaning = ann.get("meaning", "")

    mappings_text = "\n".join(
        f"  - {m['source_element']} → {m['target_element']}"
        for m in mappings
    ) or "  (none)"

    return EVAL_PROMPT_TEMPLATE.format(
        target=target,
        source=source,
        structure=structure,
        mappings_text=mappings_text,
        meaning=meaning,
    )


def parse_response(content):
    """Parse dimension scores from response."""
    scores = {}
    for dim in DIMENSIONS:
        pattern = rf'{dim}\s*[:：]\s*([1-5])(?![\d.])'
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            scores[dim] = int(match.group(1))
        else:
            scores[dim] = None
    return scores


def evaluate_one(record, existing, judge, path, retries, group=None):
    scores = existing.get("scores", {}).copy()
    missing = {dim for dim in DIMENSIONS if scores.get(dim) is None}
    if not missing:
        return existing
    answers, raw = evaluate_parts(judge, path, build_prompt(record), parse_response, missing, retries)
    for dim in missing:
        scores[dim] = answers.get(dim)
    return {"scores": scores, "raw_response": raw}


def run_evaluation(data_path, generated_dir, target_models=None, prompt_types=None,
                   output_dir=None, limit=None, retries=2):
    run_standalone(load_records(data_path), generated_dir, target_models, prompt_types,
                   output_dir or "eval_results_dim", Judge(_active_judge), evaluate_one,
                   limit, retries)


def summarize(results_dir):
    if not os.path.isdir(results_dir):
        print(f"Results directory not found: {results_dir}")
        return

    for judge_name in sorted(os.listdir(results_dir)):
        judge_dir = os.path.join(results_dir, judge_name)
        if not os.path.isdir(judge_dir):
            continue

        for model_name in sorted(os.listdir(judge_dir)):
            model_dir = os.path.join(judge_dir, model_name)
            if not os.path.isdir(model_dir):
                continue

            print(f"\n=== {judge_name} / {model_name} ===")
            for fname in sorted(os.listdir(model_dir)):
                if not fname.endswith(".json"):
                    continue
                label = fname.replace(".json", "")
                fpath = os.path.join(model_dir, fname)

                with open(fpath, "r", encoding="utf-8") as f:
                    records = json.load(f)

                if not records:
                    continue

                dim_scores = defaultdict(list)
                for pin_id, rec in records.items():
                    scores = rec.get("scores", {})
                    for dim in DIMENSIONS:
                        s = scores.get(dim)
                        if s is not None:
                            dim_scores[dim].append(s)

                print(f"  {label} ({len(records)} images)")
                dim_headers = [DIM_SHORT.get(d, d) for d in DIMENSIONS]
                print(f"    {'':>12s}  " + "  ".join(f"{h:>8s}" for h in dim_headers))
                print(f"    {'':>12s}  " + "  ".join("-" * 8 for _ in DIMENSIONS))

                means = []
                for dim in DIMENSIONS:
                    vals = dim_scores[dim]
                    if vals:
                        avg = sum(vals) / len(vals)
                        means.append(f"{avg:>8.2f}")
                    else:
                        means.append(f"{'--':>8s}")

                print(f"    {'mean':>12s}  " + "  ".join(means))

                # Also show distribution
                for dim in DIMENSIONS:
                    vals = dim_scores[dim]
                    if vals:
                        dist = defaultdict(int)
                        for v in vals:
                            dist[v] += 1
                        dist_str = " ".join(f"{k}:{dist[k]}" for k in sorted(dist.keys()))
                        print(f"    {DIM_SHORT.get(dim, dim):>12s}  n={len(vals)}  {dist_str}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dimension-based quality evaluator (1-5 scale)")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    p_run = subparsers.add_parser("eval", help="Run dimension evaluation")
    p_run.add_argument("--data", type=str, required=True, help="Path to annotations.jsonl")
    p_run.add_argument("--generated", type=str, default="generated")
    p_run.add_argument("--models", nargs="+", default=None)
    p_run.add_argument("--prompt-types", nargs="+", default=["conceptual", "descriptive"])
    p_run.add_argument("--output-dir", type=str, default="eval_results_dim")
    p_run.add_argument("--judge", type=str, default="qwen3.5", choices=JUDGES)
    p_run.add_argument("--retries", type=int, default=2)
    p_run.add_argument("--limit", type=int, default=None)

    p_sum = subparsers.add_parser("summary", help="Summarize results")
    p_sum.add_argument("--results-dir", type=str, default="eval_results_dim")

    args = parser.parse_args()

    if args.mode == "eval":
        set_judge(args.judge)
        run_evaluation(
            data_path=args.data,
            generated_dir=args.generated,
            target_models=args.models,
            prompt_types=args.prompt_types,
            output_dir=args.output_dir,
            limit=args.limit,
            retries=args.retries,
        )
    elif args.mode == "summary":
        summarize(args.results_dir)
