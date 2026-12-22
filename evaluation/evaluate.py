"""Evaluate a directory of generated images with both VMetaphor-Bench protocols."""
import argparse
import csv
from pathlib import Path

import evaluator_dimension
import evaluator_mcq
import score_dimension
import score_mcq
from benchmark import DATASET, PROMPT_TYPES, atomic_output, load_records, run_records, save_json, select_images
from judge import JUDGES, Judge
from openai import APIError


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated", type=Path, default=Path("generated"))
    parser.add_argument("--model", required=True, help="Folder name under --generated")
    parser.add_argument("--prompt-types", nargs="+", choices=PROMPT_TYPES, default=["conceptual"])
    parser.add_argument("--judge", choices=JUDGES, default="qwen3.5")
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument("--limit", type=int, help="First N IDs in annotations.jsonl")
    parser.add_argument("--retries", type=int, default=2, help="Extra attempts for incomplete answers")
    parser.add_argument("--check-only", action="store_true", help="Validate image coverage offline")
    args = parser.parse_args()
    if not args.model or Path(args.model).name != args.model or args.model.startswith("."):
        parser.error("--model must be a single visible folder name")
    if args.retries < 0 or (args.limit is not None and args.limit < 1):
        parser.error("--limit must be positive and --retries must be non-negative")
    return args


def summarize(mcq, dimensions, ids, rubrics):
    accuracy = score_mcq.compute_scores(mcq)
    ratings = score_dimension.compute_scores(dimensions)
    values = {}
    for key, label in (("domain", "Domain"), ("structure_type", "Structure"),
                       ("meaning", "Meaning"), ("element_mapping", "Mapping")):
        stat = accuracy["by_dim"].get(key)
        values[label] = f"{stat['acc'] * 100:.1f}" if stat else ""
    overall = accuracy["overall"]
    values["MCQ Overall"] = f"{overall['acc'] * 100:.1f}" if overall["total"] else ""
    for key, label in zip(score_dimension.DIMENSIONS, ("Efficacy", "Logic", "Harmony")):
        stats = ratings["by_dim"][key]
        values[label] = f"{stats['mean']:.2f}" if stats["count"] else ""
    total = ratings["overall"]
    values["Dim Overall"] = f"{total['mean']:.2f}" if total["count"] else ""
    complete = sum(
        all(mcq.get(pin, {}).get("mcq", {}).get(q["id"], {}).get("result") is not None
            for q in rubrics[pin]["mcq"])
        and all(dimensions.get(pin, {}).get("scores", {}).get(dim) is not None
                for dim in score_dimension.DIMENSIONS)
        for pin in ids
    )
    return {
        **values,
        "Complete images": complete,
        "Expected images": len(ids),
        "Scored MCQs": overall["total"],
        "Expected MCQs": sum(len(rubrics[pin]["mcq"]) for pin in ids),
        "Valid ratings": total["count"],
        "Expected ratings": len(ids) * len(score_dimension.DIMENSIONS),
    }


def print_table(rows):
    columns = ["Model", "Prompt", "Domain", "Structure", "Meaning", "Mapping", "MCQ Overall",
               "Efficacy", "Logic", "Harmony", "Dim Overall", "Status"]
    widths = [max(len(key), *(len(str(row[key])) for row in rows)) for key in columns]
    for row in [dict(zip(columns, columns)), *rows]:
        print("  ".join(str(row[key] or "--").ljust(width) for key, width in zip(columns, widths)))


def main():
    args = parse_args()
    annotations = load_records(DATASET / "annotations.jsonl")
    rubrics = load_records(DATASET / "MCQ.json")
    if annotations.keys() != rubrics.keys():
        raise ValueError("Annotation and MCQ IDs differ.")
    selections = {}
    for prompt in dict.fromkeys(args.prompt_types):
        folder = args.generated / args.model / f"{prompt}_prompt"
        selections[prompt] = select_images(folder, annotations, args.limit)
    if args.check_only:
        return 0 if all(len(ids) == len(images) for ids, images, _ in selections.values()) else 2
    if not any(images for _, images, _ in selections.values()):
        raise ValueError("No readable images matched the selected pin_ids.")

    judge = Judge(args.judge)
    scope = f"first-{args.limit}" if args.limit else "full"
    root = args.output_dir / scope
    report = root / "summary" / args.judge / args.model
    report.mkdir(parents=True, exist_ok=True)
    rows = []
    for prompt, (ids, images, issues) in selections.items():
        print(f"Evaluating {args.model} / {prompt} with {judge.model}")
        save_json(report / f"{prompt}_coverage.json", issues)
        mcq_path = root / "mcq" / args.judge / args.model / f"{prompt}_prompt_both.json"
        dim_path = root / "dimension" / args.judge / args.model / f"{prompt}_prompt.json"
        mcq = run_records(rubrics, images, judge, evaluator_mcq.evaluate_one, mcq_path,
                          args.retries, group="both")
        dimensions = run_records(annotations, images, judge, evaluator_dimension.evaluate_one,
                                 dim_path, args.retries)
        scores = summarize(mcq, dimensions, ids, rubrics)
        status = "full" if len(ids) == len(annotations) else "subset"
        if scores["Complete images"] != len(ids):
            status = "partial"
        rows.append({"Model": args.model, "Prompt": prompt, "Judge": args.judge,
                     "Judge model": judge.model, "Status": status, **scores})
        print(f"  Complete images: {scores['Complete images']}/{len(ids)} | "
              f"MCQs: {scores['Scored MCQs']}/{scores['Expected MCQs']} | "
              f"Ratings: {scores['Valid ratings']}/{scores['Expected ratings']}")
    print_table(rows)
    destination = report / ("_".join(selections) + ".csv")
    with atomic_output(destination) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Summary: {destination}")
    if any(row["Status"] == "partial" for row in rows):
        print("Partial scores. Add missing images or retry incomplete judgments with the same command.")
        return 2
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, APIError) as error:
        raise SystemExit(f"Evaluation stopped: {error}") from error
