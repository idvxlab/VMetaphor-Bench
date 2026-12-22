"""Dataset loading, image selection and resumable evaluation."""
import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from PIL import Image
from openai import APIStatusError

from judge import image_url

DATASET = Path(__file__).resolve().parents[1] / "dataset"
PROMPT_TYPES = ("conceptual", "descriptive")
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def load_records(path):
    path = Path(path)
    with path.open(encoding="utf-8") as stream:
        if path.suffix == ".jsonl":
            rows = [json.loads(line) for line in stream if line.strip()]
        else:
            rows = json.load(stream)
    records = {row["pin_id"]: row for row in rows}
    if not records or len(records) != len(rows):
        raise ValueError(f"Empty dataset or duplicate pin_id in {path}")
    return records


def select_images(directory, ids, limit=None):
    """Use the first N dataset IDs, including any missing images in the denominator."""
    if limit is not None and limit < 1:
        raise ValueError("--limit must be positive")
    if not directory.is_dir():
        raise ValueError(f"Image directory not found: {directory}")
    selected = list(ids)[:limit]
    wanted = set(selected)
    images = {}
    unknown = []
    invalid = []
    for path in directory.iterdir():
        if not path.is_file() or path.name.startswith(".") or path.suffix.lower() not in EXTENSIONS:
            continue
        if path.stem not in ids:
            unknown.append(path.name)
        elif path.stem in wanted:
            if path.stem in images:
                raise ValueError(f"Duplicate images for {path.stem} in {directory}")
            images[path.stem] = path

    missing = [pin for pin in selected if pin not in images]
    images = {pin: images[pin] for pin in selected if pin in images}
    for pin, path in list(images.items()):
        try:
            with Image.open(path) as image:
                if image.format not in {"PNG", "JPEG", "WEBP"}:
                    raise ValueError("Unsupported image format")
                image.load()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            invalid.append(pin)
            del images[pin]
    print(f"{directory}: {len(images)}/{len(selected)} images available")
    for label, values in (("Missing", missing), ("Unreadable", invalid), ("Unknown", unknown)):
        if values:
            print(f"  {label}: {len(values)} (first five: {', '.join(values[:5])})")
    return selected, images, {"missing": missing, "unreadable": invalid, "unknown": sorted(unknown)}


@contextmanager
def atomic_output(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent, delete=False)
    temp_path = Path(stream.name)
    try:
        with stream:
            yield stream
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def save_json(path, data):
    with atomic_output(path) as stream:
        json.dump(data, stream, ensure_ascii=False)


def run_records(records, images, judge, evaluate_one, output, retries, *, group=None, standalone=False):
    """Checkpoint individual images and export only the requested run for the unified CLI."""
    if retries < 0:
        raise ValueError("--retries must be non-negative")
    cache = output.parent / ".checkpoints" / output.stem
    results = {}
    # Legacy commands share a file across --limit runs. Retain previously evaluated IDs.
    if standalone and output.exists():
        results = json.loads(output.read_text(encoding="utf-8"))
    import_legacy = standalone and not cache.exists() and judge.name != "custom"
    for index, (pin, path) in enumerate(images.items(), 1):
        record = records[pin]
        signature = hashlib.sha256(path.read_bytes())
        identity = [judge.name, judge.model, str(judge.client.base_url), judge.params, record, group]
        signature.update(json.dumps(identity, sort_keys=True).encode())
        digest = signature.hexdigest()
        checkpoint = cache / f"{pin}.json"
        existing = results.get(pin, {}) if import_legacy else {}
        if checkpoint.exists():
            saved = json.loads(checkpoint.read_text(encoding="utf-8"))
            if saved["digest"] == digest:
                existing = saved["record"]
        result = evaluate_one(record, existing, judge, path, retries, group)
        if result:
            results[pin] = result
            save_json(checkpoint, {"digest": digest, "record": result})
        if index % 25 == 0 or index == len(images):
            print(f"  {output.stem}: {index}/{len(images)} images processed")
    save_json(output, results)
    return results


def evaluate_parts(judge, path, prompt, parse, missing, retries):
    """Retry the original prompt, preserving answers already parsed successfully."""
    answers = {}
    url = image_url(path)
    response = ""
    for _ in range(retries + 1):
        try:
            response = judge.ask(url, prompt)
        except APIStatusError as error:
            # Image-specific refusals can leave a partial dataset. Stop on configuration errors.
            if error.status_code != 400 or error.code not in {"content_policy_violation", "image_parse_error", "invalid_image"}:
                raise
            print(f"  {path.stem}: judge rejected this image ({error.code})")
            break
        for key, value in parse(response).items():
            if key in missing and value is not None:
                answers[key] = value
        missing = missing.difference(answers)
        if not missing:
            break
    if missing:
        print(f"  {path.stem}: incomplete response for {', '.join(sorted(missing))}")
    return answers, response


def run_standalone(records, generated_dir, target_models, prompt_types, output_dir,
                   judge, evaluate_one, limit, retries, group=None):
    root = Path(generated_dir)
    models = target_models or sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    for model in models:
        if Path(model).name != model or model.startswith("."):
            raise ValueError(f"Invalid model directory: {model}")
        for prompt_type in prompt_types or PROMPT_TYPES:
            if prompt_type not in PROMPT_TYPES:
                raise ValueError(f"Unknown prompt type: {prompt_type}")
            folder = root / model / f"{prompt_type}_prompt"
            if not folder.is_dir():
                print(f"Skipping missing directory: {folder}")
                continue
            _, images, _ = select_images(folder, records, limit)
            if not images:
                continue
            suffix = f"_{group}" if group else ""
            output = Path(output_dir) / judge.name / model / f"{folder.name}{suffix}.json"
            run_records(records, images, judge, evaluate_one, output, retries, group=group, standalone=True)
            print(f"Saved {output}")
