"""
Compute dimension scores (1-5 Likert) from evaluation results.

Scans eval_results_dim directory and computes per-dimension mean scores.

Usage:
    python score_dimension.py --results-dir eval_results_dim
    python score_dimension.py --results-dir eval_results_dim --judges qwen3.5 --models qwenimage
    python score_dimension.py --results-dir eval_results_dim --csv scores_dim.csv
"""

import json
import os
import csv
import argparse
from collections import defaultdict

DIMENSIONS = ["metaphoric_efficacy", "metaphor_logic", "perceptual_harmony"]

DIM_SHORT = {
    "metaphoric_efficacy": "efficacy",
    "metaphor_logic": "logic",
    "perceptual_harmony": "harmony",
}


def load_results(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_scores(records):
    """Compute per-dimension mean and overall mean from dimension results.

    Returns: {
        "by_dim": {"metaphoric_efficacy": {"sum": N, "count": N, "mean": float, "dist": {1: n, ...}}, ...},
        "overall": {"sum": N, "count": N, "mean": float},
    }
    """
    by_dim = {d: {"sum": 0, "count": 0, "dist": defaultdict(int)} for d in DIMENSIONS}
    overall = {"sum": 0, "count": 0}

    for pin_id, rec in records.items():
        scores = rec.get("scores", {})
        for dim in DIMENSIONS:
            s = scores.get(dim)
            if s is not None:
                by_dim[dim]["sum"] += s
                by_dim[dim]["count"] += 1
                by_dim[dim]["dist"][s] += 1
                overall["sum"] += s
                overall["count"] += 1

    for dim in DIMENSIONS:
        c = by_dim[dim]["count"]
        by_dim[dim]["mean"] = by_dim[dim]["sum"] / c if c else 0
        by_dim[dim]["dist"] = dict(by_dim[dim]["dist"])

    c = overall["count"]
    overall["mean"] = overall["sum"] / c if c else 0

    return {"by_dim": by_dim, "overall": overall}


def scan_results_dir(results_dir, judges=None, models=None, prompt_types=None):
    """Scan eval_results_dim directory and yield (judge, model, prompt_label, file_path)."""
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


def print_scores(all_scores, show_dist=True):
    """Pretty-print dimension scores grouped by judge and model."""
    grouped = defaultdict(list)
    for entry in all_scores:
        key = (entry["judge"], entry["model"])
        grouped[key].append(entry)

    dim_headers = [DIM_SHORT[d] for d in DIMENSIONS]

    for (judge, model), entries in sorted(grouped.items()):
        print(f"\nJudge: {judge} | Model: {model}")
        print(f"  {'':30s} " + "  ".join(f"{h:>8s}" for h in dim_headers) + f"  {'overall':>8s}" + f"  {'n':>5s}")
        print(f"  {'-'*30} " + "  ".join("-" * 8 for _ in DIMENSIONS) + f"  {'-'*8}" + f"  {'-'*5}")

        for entry in sorted(entries, key=lambda e: e["prompt_label"]):
            scores = entry["scores"]
            label = entry["prompt_label"]
            if len(label) > 30:
                label = label[:27] + "..."

            cells = []
            for d in DIMENSIONS:
                ds = scores["by_dim"].get(d)
                if ds and ds["count"] > 0:
                    cells.append(f"{ds['mean']:>8.2f}")
                else:
                    cells.append(f"{'--':>8s}")

            ov = scores["overall"]
            ov_str = f"{ov['mean']:>8.2f}" if ov["count"] > 0 else f"{'--':>8s}"
            n_str = f"{ov['count'] // len(DIMENSIONS):>5d}" if ov["count"] > 0 else f"{'--':>5s}"

            print(f"  {label:30s} " + "  ".join(cells) + f"  {ov_str}" + f"  {n_str}")

            if show_dist:
                for d in DIMENSIONS:
                    ds = scores["by_dim"].get(d)
                    if ds and ds["count"] > 0:
                        dist = ds["dist"]
                        dist_str = " ".join(f"{k}:{dist[k]}" for k in sorted(dist.keys()))
                        print(f"    {DIM_SHORT[d]:>12s}  n={ds['count']}  {dist_str}")


def export_csv(all_scores, csv_path):
    """Export dimension scores to CSV."""
    headers = ["judge", "model", "prompt_label"] + [DIM_SHORT[d] for d in DIMENSIONS] + ["overall", "n"]

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        for entry in sorted(all_scores, key=lambda e: (e["judge"], e["model"], e["prompt_label"])):
            scores = entry["scores"]
            row = [entry["judge"], entry["model"], entry["prompt_label"]]

            for d in DIMENSIONS:
                ds = scores["by_dim"].get(d)
                if ds and ds["count"] > 0:
                    row.append(f"{ds['mean']:.4f}")
                else:
                    row.append("")

            ov = scores["overall"]
            row.append(f"{ov['mean']:.4f}" if ov["count"] > 0 else "")
            row.append(str(ov["count"] // len(DIMENSIONS)) if ov["count"] > 0 else "")

            writer.writerow(row)

    print(f"\nCSV exported to {csv_path}")


def main():
    parser = argparse.ArgumentParser(description="Compute dimension scores from evaluation results")
    parser.add_argument("--results-dir", type=str, default="eval_results_dim")
    parser.add_argument("--judges", nargs="+", default=None, help="Filter by judge name(s)")
    parser.add_argument("--models", nargs="+", default=None, help="Filter by model name(s)")
    parser.add_argument("--prompt-types", nargs="+", default=None,
                        help="Filter by prompt type keyword(s)")
    parser.add_argument("--csv", type=str, default=None, help="Export results to CSV file")
    parser.add_argument("--no-dist", action="store_true", help="Hide score distribution")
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

    print_scores(all_scores, show_dist=not args.no_dist)

    if args.csv:
        export_csv(all_scores, args.csv)


if __name__ == "__main__":
    main()
