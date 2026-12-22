# VMetaphor-Bench data

The benchmark contains 1,500 visual metaphors across ten thematic categories. Each sample has two generation prompts, a style suffix, structured annotations and a set of multiple-choice questions. The images being evaluated come from your generator.

## Files

- [annotations.jsonl](annotations.jsonl) contains one JSON object per line. Read `pin_id` as a string so that large IDs retain every digit.
- [MCQ.json](MCQ.json) contains an array of 1,500 objects. Join the files by `pin_id`. Each object includes the target, source and structure under `annotation`, and the question list under `mcq`.

| Annotation field | Description |
| --- | --- |
| `pin_id` | Unique string ID and generated image filename stem |
| `label` | One of the ten thematic categories |
| `img_url` | Original reference image URL on Pinterest's CDN |
| `annotation.target_domain` | Subject being described |
| `annotation.source_domain` | Concept lending a property to the target |
| `annotation.structure_type` | `fusion` (1,199), `replacement` (231), or `juxtaposition` (70) |
| `annotation.meaning` | Intended metaphorical message |
| `annotation.mappings` | List of source and target element pairs |
| `prompts.conceptual_prompt` | Domains, implied structure and intended meaning |
| `prompts.descriptive_prompt` | Concrete visual realization |
| `prompts.style_suffix` | Style to append in both settings |

## Generation example

Use the prompt and style only. The target, source, mappings, reference image and MCQ answers are evaluation metadata. Each prompt setting uses one output per ID.

```python
import json
from pathlib import Path

with Path("dataset/annotations.jsonl").open(encoding="utf-8") as stream:
    sample = json.loads(next(stream))
for setting in ("conceptual", "descriptive"):
    fields = sample["prompts"]
    prompt = fields[f"{setting}_prompt"] + "\n\nStyle: " + fields["style_suffix"]
    path = Path("generated/my_model") / f"{setting}_prompt" / (sample["pin_id"] + ".png")
    print(path, prompt, sep="\n")
```

## Question format

| Level | Question IDs | Dimension | Count |
| --- | --- | --- | ---: |
| L1 | Q1, Q2 | Target and source domain presence | 3,000 |
| L2 | Q3 | Structure type | 1,500 |
| L3 | Q4 | Intended meaning | 1,500 |
| L4 | Q5_1, Q5_2, … | One question per annotated correspondence | 3,594 |

Each question has four options. The `gt` field is the correct option letter. The insufficient-evidence option is worded as “Cannot be determined” or “No clear visual correspondence”.

```json
{
  "id": "Q5_1",
  "dimension": "element_mapping",
  "question": "What does 'grenade' visually correspond to in this image?",
  "options": {
    "A": "skull",
    "B": "spinal cord",
    "C": "brain",
    "D": "No clear visual correspondence"
  },
  "gt": "C"
}
```

## Release notes

This release incorporates seven source/target direction corrections with revised mapping questions and one missing meaning with its Q4 answer. It also normalizes structure labels to lowercase and aligns the metadata for `1007328641659041133` with its existing Q3 answer, `fusion`. Use both files from the same release. The table in the main README reports the paper's published measurements.

## Attribution and source images

Annotations and prompts are distributed under [CC BY 4.0](LICENSE). The original images are linked by URL and are subject to their creators' rights. To visit a Pinterest page, use `https://www.pinterest.com/pin/{pin_id}/`. Source images are unnecessary for generation and evaluation.
