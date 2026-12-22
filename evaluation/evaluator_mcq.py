"""
MCQ evaluator v4 — two-group split to prevent data leakage.

- Group A (no prior knowledge): Q1 (target), Q2 (source), Q3 (structure), Q4 (meaning)
  → Judge sees only image + concept definitions + questions. No domain names given.
- Group B (given domains):      Q5_x (element mapping)
  → Judge sees image + GT target/source as context.

Q5 is isolated because its questions mention source elements and target elements
in the options, which would leak domain information to Q1/Q2.

Usage:
    python evaluator_mcq.py rubrics --rubrics ../dataset/MCQ.json --generated generated --models qwenimage --prompt-types conceptual
    python evaluator_mcq.py rubrics --rubrics ../dataset/MCQ.json --generated generated --group a
    python evaluator_mcq.py rubrics --rubrics ../dataset/MCQ.json --generated generated --group b
    python evaluator_mcq.py summary --results-dir eval_results_mcq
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


# Group A: Q1, Q2, Q3, Q4 — no domain leakage
GROUP_A_DIMS = {"target_domain", "source_domain", "structure_type", "meaning"}
# Group B: Q5 — needs domain context, isolated to prevent leakage
GROUP_B_DIMS = {"element_mapping"}

GROUP_A_CONCEPTS = (
    "You are an expert in visual metaphor analysis.\n\n"
    "## Key Concepts\n"
    "A **visual metaphor** compares two concepts by visually mapping one onto another, "
    "implying a shared property or relationship between them.\n\n"
    "- **Target domain**: The subject being described — what the image is ultimately "
    "\"about\". It receives a property from the source domain. "
    "For example, in \"french fries are deadly\", french fries are the target domain.\n\n"
    "- **Source domain**: The concept used to describe or characterize the target — "
    "it lends a property to the target. "
    "For example, in \"french fries are deadly\", bullets serve as the source domain, "
    "lending the property \"deadly\" to french fries.\n\n"
    "Note: Either domain may appear literally or be implied in the image. "
    "There is no fixed rule about which one is visually depicted.\n\n"
    "- **Structure type**: How the two domains are visually presented in the image. "
    "There are three strategies:\n\n"
    "  - **Replacement**: Only one domain's element is directly visible. The other "
    "domain is ABSENT and must be inferred from the surrounding visual context. "
    "For example, a light bulb's position is occupied by a tree — the tree is "
    "visible, but the light bulb is absent and inferred from the lamp context.\n\n"
    "  - **Fusion**: Two normally distinct objects are physically merged into a "
    "single gestalt. Both domains are simultaneously present in ONE object, "
    "combined in a way that is physically impossible. For example, a globe "
    "with an ice-cream surface — one single object exhibiting features of "
    "both earth and ice cream.\n\n"
    "  - **Juxtaposition**: Both domains are depicted as separate, complete objects "
    "within the same scene. Their metaphorical connection is suggested through "
    "visual similarity in form, position, or spatial arrangement. For example, "
    "a car placed alongside a cheetah to suggest speed.\n\n"
    "- **Meaning**: The message the image conveys through the comparison of the two domains. "
    "For example, an image blending earth and ice cream might convey \"the earth is melting\".\n"
)

GROUP_B_CONCEPTS = (
    "You are an expert in visual metaphor analysis.\n\n"
    "## Key Concepts\n"
    "A **visual metaphor** communicates an abstract idea by visually mapping one concept onto another.\n\n"
    "- **Element mapping**: The specific visual correspondence between a element "
    "from the source domain and a concept or element from the target domain. "
    "For example, if a rose represents love, the \"thorns\" (source element) might "
    "visually correspond to \"emotional pain\" (target element).\n"
)


def build_group_a_prompt(mcq_list):
    """Group A: concept definitions + Q1/Q2/Q3/Q4, no domain names given."""
    lines = [
        GROUP_A_CONCEPTS,
        "## Task",
        "Look at the image carefully and answer each of the following multiple-choice questions.",
        "Base your judgment ONLY on what is visually present in the image.",
        "",
        "For EACH question, respond with ONLY the question ID and the letter answer.",
        "Use this exact format (one per line):",
        "",
    ]
    for q in mcq_list:
        lines.append(f"  {q['id']}: <letter>")
    lines.append("")
    lines.append("Do not explain. Do not add any other text.")
    lines.append("")
    lines.append("---")
    lines.append("")
    for q in mcq_list:
        options_text = "\n".join(f"  {k}. {v}" for k, v in sorted(q["options"].items()))
        lines.append(f"**{q['id']}**: {q['question']}")
        lines.append(options_text)
        lines.append("")
    return "\n".join(lines)


def build_group_b_prompt(mcq_list, target, source):
    """Group B: element mapping questions with GT domains as context."""
    lines = [
        GROUP_B_CONCEPTS,
        "## Context (Given)",
        f"- Target domain: **{target}**",
        f"- Source domain: **{source}**",
        "",
        "## Task",
        "Given the target and source domains above, look at the image carefully and "
        "answer each of the following multiple-choice questions.",
        "Base your judgment ONLY on what is visually present in the image.",
        "",
        "For EACH question, respond with ONLY the question ID and the letter answer.",
        "Use this exact format (one per line):",
        "",
    ]
    for q in mcq_list:
        lines.append(f"  {q['id']}: <letter>")
    lines.append("")
    lines.append("Do not explain. Do not add any other text.")
    lines.append("")
    lines.append("---")
    lines.append("")
    for q in mcq_list:
        options_text = "\n".join(f"  {k}. {v}" for k, v in sorted(q["options"].items()))
        lines.append(f"**{q['id']}**: {q['question']}")
        lines.append(options_text)
        lines.append("")
    return "\n".join(lines)


def parse_batch_response(content, mcq_list):
    """Parse batch response into per-question results."""
    results = {}
    if not content:
        return results
    for q in mcq_list:
        qid = q["id"]
        gt = q["gt"].upper()
        pattern = rf'{re.escape(qid)}\s*[:：\-]\s*([A-D])\b'
        match = re.search(pattern, content, re.IGNORECASE)
        if match:
            predicted = match.group(1).upper()
            results[qid] = {
                "dimension": q["dimension"],
                "result": {
                    "correct": predicted == gt,
                    "predicted": predicted,
                    "answer_key": gt,
                },
            }
        else:
            results[qid] = {
                "dimension": q["dimension"],
                "result": None,
            }
    return results


def evaluate_one(record, existing, judge, path, retries, group="both"):
    # A legacy export can contain a different question numbering scheme.
    old = existing.get("mcq", {})
    mcq = {}
    for question in record["mcq"]:
        key = question["id"]
        item = old.get(key, {})
        answer = item.get("result")
        if (answer and item.get("dimension") == question["dimension"]
                and answer.get("answer_key") == question["gt"]):
            mcq[key] = item
    ann = record["annotation"]
    for label, dims in (("a", GROUP_A_DIMS), ("b", GROUP_B_DIMS)):
        if group not in (label, "both"):
            continue
        questions = [q for q in record["mcq"] if q["dimension"] in dims]
        missing = {q["id"] for q in questions if not mcq.get(q["id"], {}).get("result")}
        if not missing:
            continue
        if label == "a":
            prompt = build_group_a_prompt(questions)
        else:
            prompt = build_group_b_prompt(questions, ann["target_domain"], ann["source_domain"])

        def parse(content):
            return {key: data["result"] for key, data in parse_batch_response(content, questions).items()}

        answers, _ = evaluate_parts(judge, path, prompt, parse, missing, retries)
        for q in questions:
            key = q["id"]
            if key in missing:
                mcq[key] = {"dimension": q["dimension"], "result": answers.get(key)}
    return {"mcq": mcq}


def run_evaluation(rubrics_path, generated_dir, target_models=None, prompt_types=None,
                   output_dir=None, group="both", limit=None, retries=2):
    run_standalone(load_records(rubrics_path), generated_dir, target_models, prompt_types,
                   output_dir or "eval_results_v4", Judge(_active_judge), evaluate_one,
                   limit, retries, group)


def summarize(results_dir):
    """Print a summary table from eval_results_v4/ directory structure."""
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

                mcq_by_dim = defaultdict(lambda: {"correct": 0, "total": 0})
                for pin_id, rec in records.items():
                    for qid, qr in rec.get("mcq", {}).items():
                        dim = qr["dimension"]
                        r = qr.get("result")
                        if r is not None:
                            mcq_by_dim[dim]["total"] += 1
                            if r.get("correct"):
                                mcq_by_dim[dim]["correct"] += 1

                print(f"  {label} ({len(records)} images)")
                for dim, stats in sorted(mcq_by_dim.items()):
                    acc = stats["correct"] / stats["total"] if stats["total"] else 0
                    print(f"    {dim}: {acc:.1%} ({stats['correct']}/{stats['total']})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MCQ evaluator v4 (Group A/B split)")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    p_run = subparsers.add_parser("rubrics", help="Run Group A/B MCQ evaluation")
    p_run.add_argument("--rubrics", type=str, required=True)
    p_run.add_argument("--generated", type=str, default="generated")
    p_run.add_argument("--models", nargs="+", default=None)
    p_run.add_argument("--prompt-types", nargs="+", default=["conceptual", "descriptive"])
    p_run.add_argument("--output-dir", type=str, default="eval_results_v4")
    p_run.add_argument("--judge", type=str, default="qwen3.5", choices=JUDGES)
    p_run.add_argument("--group", type=str, default="both", choices=["a", "b", "both"])
    p_run.add_argument("--retries", type=int, default=2)
    p_run.add_argument("--limit", type=int, default=None)

    p_sum = subparsers.add_parser("summary", help="Summarize results")
    p_sum.add_argument("--results-dir", type=str, default="eval_results_v4")

    args = parser.parse_args()

    if args.mode == "rubrics":
        set_judge(args.judge)
        run_evaluation(
            rubrics_path=args.rubrics,
            generated_dir=args.generated,
            target_models=args.models,
            prompt_types=args.prompt_types,
            output_dir=args.output_dir,
            group=args.group,
            limit=args.limit,
            retries=args.retries,
        )
    elif args.mode == "summary":
        summarize(args.results_dir)
