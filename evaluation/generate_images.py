"""Batch image generation for visual metaphor benchmark.

Usage:
    # Generate with FLUX.1
    python generate_images.py --data ../dataset/annotations.jsonl --model flux1 --prompt-types conceptual descriptive

    # Generate with style suffix appended
    python generate_images.py --data ../dataset/annotations.jsonl --model gptimage15 --prompt-types conceptual

    # Resume from index 100, limit 50 samples
    python generate_images.py --data ../dataset/annotations.jsonl --model flux1 --start 100 --limit 50

    # Dry run (preview output paths without generating)
    python generate_images.py --data ../dataset/annotations.jsonl --model flux1 --dry-run
"""

import json
import argparse
import time
from pathlib import Path


PROMPT_TYPES = ["conceptual", "descriptive"]


def load_annotations(path):
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def get_prompt_text(record, prompt_type, with_style=True):
    """Extract prompt text from record. Optionally append style suffix."""
    prompts = record.get("prompts", {})
    key = f"{prompt_type}_prompt"
    text = prompts.get(key)
    if text and with_style:
        style = prompts.get("style_suffix", "")
        if style:
            text = f"{text}\n\nStyle: {style}"
    return text


def main():
    parser = argparse.ArgumentParser(description="Generate images for visual metaphor benchmark.")
    parser.add_argument("--data", type=str, required=True, help="Path to annotations.jsonl")
    parser.add_argument("--model", type=str, required=True, choices=["flux1", "gptimage15"],
                        help="Generator model name (e.g., flux1, gptimage15)")
    parser.add_argument("--prompt-types", nargs="+", default=["conceptual", "descriptive"],
                        choices=PROMPT_TYPES, help="Which prompt types to generate")
    parser.add_argument("--output", type=str, default="generated", help="Output directory")
    parser.add_argument("--model-path", help="FLUX.1 checkpoint directory or Hugging Face ID")
    parser.add_argument("--device", type=str, default="cuda")
    parser.add_argument("--no-style", action="store_true", help="Do NOT append style_suffix to prompt")
    parser.add_argument("--start", type=int, default=0, help="Start index (for resuming)")
    parser.add_argument("--limit", type=int, default=None, help="Max number of records to process")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--dry-run", action="store_true", help="Only print planned outputs, no generation")
    args = parser.parse_args()

    if args.start < 0 or (args.limit is not None and args.limit < 1):
        parser.error("--start must be non-negative and --limit must be positive")
    if args.model_path and args.model != "flux1":
        parser.error("--model-path applies to flux1")
    # Load data
    records = load_annotations(args.data)
    end = min(args.start + args.limit, len(records)) if args.limit else len(records)
    records = records[args.start:end]
    print(f"Loaded {len(records)} records (index {args.start} to {end})")
    print(f"Prompt types: {args.prompt_types}")
    print(f"Model: {args.model}")

    # Output structure: generated/{model}/{prompt_type}_prompt/{pin_id}.png
    output_root = Path(args.output)
    with_style = not args.no_style

    if args.dry_run:
        for record in records:
            pin_id = record["pin_id"]
            for pt in args.prompt_types:
                text = get_prompt_text(record, pt, with_style)
                if not text:
                    continue
                out_path = output_root / args.model / f"{pt}_prompt" / f"{pin_id}.png"
                print(f"  {out_path}")
        return

    # Load model
    print(f"Loading model {args.model}...")
    from generator import load_model

    options = {"model_path": args.model_path} if args.model_path else {}
    generator = load_model(args.model, device=args.device, **options)
    print("Model loaded.")

    # Generate
    done, skipped, failed = 0, 0, 0

    for i, record in enumerate(records):
        pin_id = record["pin_id"]

        for pt in args.prompt_types:
            text = get_prompt_text(record, pt, with_style)
            if not text:
                continue

            out_dir = output_root / args.model / f"{pt}_prompt"
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"{pin_id}.png"

            # Skip existing (resume support)
            if out_path.exists():
                skipped += 1
                continue

            print(f"[{args.start + i + 1}/{end}] {pin_id} / {pt}")
            try:
                t0 = time.time()
                image = generator.generate(text, seed=args.seed)
                temporary = out_path.with_suffix(".png.tmp")
                image.save(temporary, format="PNG")
                temporary.replace(out_path)
                done += 1
                print(f"  Saved ({time.time() - t0:.1f}s)")
            except Exception as e:
                failed += 1
                print(f"  FAILED: {e}")

    print(f"\nDone: {done} generated, {skipped} skipped, {failed} failed")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
