"""
Compute MCQ accuracy scores from evaluation results.

Scans eval_results directory and computes per-dimension and overall accuracy.

Usage:
    # Score everything in the directory
    python score_mcq.py --results-dir eval_results

    # Filter by judge, model, prompt type
    python score_mcq.py --results-dir eval_results --judges qwen3.5 --models qwenimage --prompt-types conceptual

    # Export to CSV
    python score_mcq.py --results-dir eval_results --csv scores.csv
"""

import json
import os
import csv
import argparse
from collections import defaultdict

DIMENSION_ORDER = [
    "domain",
    "structure_type",
    "element_mapping",
    "meaning",
]

DIM_SHORT = {
    "domain": "domain",
    "structure_type": "structure",
    "element_mapping": "mapping",
    "meaning": "meaning",
}

# Merge target_domain and source_domain into "domain"
MERGE_DIMS = {
    "target_domain": "domain",
    "source_domain": "domain",
}


def load_results(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_scores(records):
    """Compute per-dimension and overall accuracy from a results dict.

    Returns: {
        "by_dim": {"domain": {"correct": N, "total": N, "acc": float}, ...},
        "overall": {"correct": N, "total": N, "acc": float},
    }
    """
    by_dim = defaultdict(lambda: {"correct": 0, "total": 0})
    overall = {"correct": 0, "total": 0}

    for pin_id, rec in records.items():
        for qid, qr in rec.get("mcq", {}).items():
            dim = qr.get("dimension", "unknown")
            dim = MERGE_DIMS.get(dim, dim)
            r = qr.get("result")
            if r is None:
                continue
            by_dim[dim]["total"] += 1
            overall["total"] += 1
            if r.get("correct"):
                by_dim[dim]["correct"] += 1
                overall["correct"] += 1

    # Compute accuracy
    for dim in by_dim:
        t = by_dim[dim]["total"]
        by_dim[dim]["acc"] = by_dim[dim]["correct"] / t if t else 0

    t = overall["total"]
    overall["acc"] = overall["correct"] / t if t else 0

    return {"by_dim": dict(by_dim), "overall": overall}


def scan_results_dir(results_dir, judges=None, models=None, prompt_types=None):
    """Scan eval_results directory and yield (judge, model, prompt_label, file_path)."""
    if not os.path.isdir(results_dir):
        print(f"Directory not found: {results_dir}")
        return

    for judge_name in sorted(os.listdir(results_dir)):
        judge_dir = os.path.join(results_dir, judge_name)
        if not os.path.isdir(judge_dir) or judge_name.startswith("."):
            continue
        if judges and judge_name not in judges:
            continue

        for model_name in sorted(os.listdir(judge_dir)):
            model_dir = os.path.join(judge_dir, model_name)
            if not os.path.isdir(model_dir) or model_name.startswith("."):
                continue
            if models and model_name not in models:
                continue

            for fname in sorted(os.listdir(model_dir)):
                if not fname.endswith(".json"):
                    continue
                prompt_label = fname.replace(".json", "")

                if prompt_types:
                    if not any(pt in prompt_label for pt in prompt_types):
                        continue

                fpath = os.path.join(model_dir, fname)
                yield judge_name, model_name, prompt_label, fpath


def print_scores(all_scores):
    """Pretty-print scores grouped by judge and model."""
    grouped = defaultdict(list)
    for entry in all_scores:
        key = (entry["judge"], entry["model"])
        grouped[key].append(entry)

    # Collect all dimensions that appear
    all_dims = []
    for entry in all_scores:
        for dim in entry["scores"]["by_dim"]:
            if dim not in all_dims:
                all_dims.append(dim)
    dims = [d for d in DIMENSION_ORDER if d in all_dims]
    dims += [d for d in all_dims if d not in dims]

    dim_headers = [DIM_SHORT.get(d, d) for d in dims]

    for (judge, model), entries in sorted(grouped.items()):
        print(f"\nJudge: {judge} | Model: {model}")
        print(f"  {'':30s} " + "  ".join(f"{h:>8s}" for h in dim_headers) + f"  {'overall':>8s}" + f"  {'n':>5s}")
        print(f"  {'-'*30} " + "  ".join("-" * 8 for _ in dims) + f"  {'-'*8}" + f"  {'-'*5}")

        for entry in sorted(entries, key=lambda e: e["prompt_label"]):
            scores = entry["scores"]
            label = entry["prompt_label"]
            if len(label) > 30:
                label = label[:27] + "..."

            cells = []
            for d in dims:
                ds = scores["by_dim"].get(d)
                if ds and ds["total"] > 0:
                    cells.append(f"{ds['acc']:>7.1%}")
                else:
                    cells.append(f"{'--':>8s}")

            ov = scores["overall"]
            ov_str = f"{ov['acc']:>7.1%}" if ov["total"] > 0 else f"{'--':>8s}"
            n_str = f"{ov['total']:>5d}" if ov["total"] > 0 else f"{'--':>5s}"

            print(f"  {label:30s} " + "  ".join(cells) + f"  {ov_str}" + f"  {n_str}")


def export_csv(all_scores, csv_path):
    """Export scores to CSV."""
    all_dims = []
    for entry in all_scores:
        for dim in entry["scores"]["by_dim"]:
            if dim not in all_dims:
                all_dims.append(dim)
    dims = [d for d in DIMENSION_ORDER if d in all_dims]
    dims += [d for d in all_dims if d not in dims]

    headers = ["judge", "model", "prompt_label"] + dims + ["overall", "n"]

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        for entry in sorted(all_scores, key=lambda e: (e["judge"], e["model"], e["prompt_label"])):
            scores = entry["scores"]
            row = [entry["judge"], entry["model"], entry["prompt_label"]]

            for d in dims:
                ds = scores["by_dim"].get(d)
                if ds and ds["total"] > 0:
                    row.append(f"{ds['acc']:.4f}")
                else:
                    row.append("")

            ov = scores["overall"]
            row.append(f"{ov['acc']:.4f}" if ov["total"] > 0 else "")
            row.append(str(ov["total"]) if ov["total"] > 0 else "")

            writer.writerow(row)

    print(f"\nCSV exported to {csv_path}")


def main():
    parser = argparse.ArgumentParser(description="Compute MCQ accuracy scores from evaluation results")
    parser.add_argument("--results-dir", type=str, default="eval_results")
    parser.add_argument("--judges", nargs="+", default=None, help="Filter by judge name(s)")
    parser.add_argument("--models", nargs="+", default=None, help="Filter by model name(s)")
    parser.add_argument("--prompt-types", nargs="+", default=None,
                        help="Filter by prompt type keyword(s), e.g. 'conceptual' 'descriptive'")
    parser.add_argument("--csv", type=str, default=None, help="Export results to CSV file")
    args = parser.parse_args()

    all_scores = []

    for judge, model, prompt_label, fpath in scan_results_dir(
        args.results_dir,
        judges=args.judges,
        models=args.models,
        prompt_types=args.prompt_types,
    ):
        records = load_results(fpath)
        if not records:
            continue

        scores = compute_scores(records)
        all_scores.append({
            "judge": judge,
            "model": model,
            "prompt_label": prompt_label,
            "scores": scores,
        })

    if not all_scores:
        print("No results found.")
        return

    print_scores(all_scores)

    if args.csv:
        export_csv(all_scores, args.csv)


if __name__ == "__main__":
    main()
