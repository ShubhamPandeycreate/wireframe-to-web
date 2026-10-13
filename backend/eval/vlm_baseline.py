"""Compare the classical pipeline with the vision-language model baseline.

The two systems are not directly comparable on IoU: the detector returns boxes,
the model returns HTML with no coordinates. What can be compared is the
*inventory* — how many navs, cards, buttons and so on each system reports for
the same sketch, against the known ground truth.

That is a weaker measure than detection accuracy, and it flatters whichever
system guesses the right number of things for the wrong reasons. It is reported
as element-count agreement, not as precision.

    python -m eval.vlm_baseline --count 6
"""
import argparse
import asyncio
import base64
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

import cv2

from app.services.detect import detect_elements
from app.services.gemini_service import stream_gemini
from app.services.preprocess import enhance_to_binary

DATA_DIR = Path(__file__).resolve().parent / "dataset"
RESULTS = Path(__file__).resolve().parent / "results_vlm.md"
# Model output is kept so the table can be re-scored without new API calls, and
# so a reader can check any row against what the model actually wrote.
CACHE = Path(__file__).resolve().parent / "vlm_outputs"

# The services render provider failures as HTML cards. Those are outages, not
# answers, and scoring them would blame the model for a timeout.
FAILURE_MARKERS = ("Generation Error", "Initialization Error")

# How an element class shows up in generated markup.
HTML_PATTERNS = {
    "nav": r"<nav\b",
    "heading": r"<h[12]\b",
    "text": r"<p\b",
    "button": r"<button\b",
    "input": r"<input\b",
    "image": r"<img\b",
    "card": r'class="[^"]*\brounded-[^"]*border[^"]*"',
    "avatar": r"rounded-full",
}
CLASSES = list(HTML_PATTERNS)


def count_html(html: str) -> dict:
    return {k: len(re.findall(p, html, re.I)) for k, p in HTML_PATTERNS.items()}


def count_tree(binary) -> dict:
    counts = defaultdict(int)

    def walk(nodes):
        for node in nodes:
            counts[node.kind] += 1
            walk(node.children)

    walk(detect_elements(binary))
    return {k: counts.get(k, 0) for k in CLASSES}


def truth_counts(sample: str) -> dict:
    elements = json.loads((DATA_DIR / "flat" / f"{sample}.json").read_text())["elements"]
    counts = defaultdict(int)
    for item in elements:
        counts[item["kind"]] += 1
    return {k: counts.get(k, 0) for k in CLASSES}


async def generate_with_gemini(sample: str, image_bytes: bytes):
    """Return (html, failed). Successful output is cached; failures are not.

    The cache is tied to the photo's bytes, not just the sketch's name. When
    the dataset is regenerated the photo changes, and reusing the old output
    would compare the detector on one image against the model on another.
    """
    cached = CACHE / f"{sample}.html"
    index_path = CACHE / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    digest = hashlib.sha256(image_bytes).hexdigest()
    if cached.exists() and index.get(sample) == digest:
        return cached.read_text(encoding="utf-8"), False

    data_url = "data:image/jpeg;base64," + base64.b64encode(image_bytes).decode()
    chunks = []
    async for chunk in stream_gemini(image=data_url):
        chunks.append(chunk)
    html = "".join(chunks)

    if any(marker in html for marker in FAILURE_MARKERS):
        return html, True
    CACHE.mkdir(exist_ok=True)
    cached.write_text(html, encoding="utf-8")
    index[sample] = digest
    index_path.write_text(json.dumps(index, indent=1))
    return html, False


def error_table(label: str, totals: dict, truth: dict) -> list:
    lines = [f"### {label}", "", "| Class | Ground truth | Reported | Error |",
             "|---|---:|---:|---:|"]
    total_error = 0
    for kind in CLASSES:
        error = totals[kind] - truth[kind]
        total_error += abs(error)
        lines.append(f"| {kind} | {truth[kind]} | {totals[kind]} | {error:+d} |")
    denominator = sum(truth.values()) or 1
    lines.append(
        f"| **total** | **{sum(truth.values())}** | **{sum(totals.values())}** | "
        f"**{total_error} ({total_error / denominator:.0%} of elements)** |"
    )
    return lines + [""]


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=6,
                        help="test samples to send to the model (each is an API call)")
    args = parser.parse_args()

    index = json.loads((DATA_DIR / "index.json").read_text())
    samples = index["test"][: args.count]

    truth_total = defaultdict(int)
    cv_total = defaultdict(int)
    vlm_total = defaultdict(int)
    rows = []

    for sample in samples:
        photo = (DATA_DIR / "photo" / f"{sample}.jpg").read_bytes()
        truth = truth_counts(sample)

        binary, _ = enhance_to_binary(photo)
        cv_counts = count_tree(binary)

        print(f"{sample}: asking the model ...", flush=True)
        html, failed = await generate_with_gemini(sample, photo)
        cv_error = sum(abs(cv_counts[k] - truth[k]) for k in CLASSES)

        if failed:
            # Excluded from both columns so the two systems are summed over
            # exactly the same sketches.
            rows.append((sample, sum(truth.values()), cv_error, None, 0))
            print("  provider failure - excluded from the comparison")
            continue

        vlm_counts = count_html(html)
        for kind in CLASSES:
            truth_total[kind] += truth[kind]
            cv_total[kind] += cv_counts[kind]
            vlm_total[kind] += vlm_counts[kind]

        vlm_error = sum(abs(vlm_counts[k] - truth[k]) for k in CLASSES)
        rows.append((sample, sum(truth.values()), cv_error, vlm_error, len(html)))
        print(f"  elements={sum(truth.values())} cv_error={cv_error} vlm_error={vlm_error}")

    scored = [r for r in rows if r[3] is not None]
    if not scored:
        # A provider outage is not a result. Leave the last real table alone.
        print("\nevery call failed; results_vlm.md was left unchanged")
        return
    out = [
        "# Classical pipeline vs vision-language model",
        "",
        f"Element-count agreement on {len(scored)} photographed sketches from the "
        f"test split ({len(rows) - len(scored)} excluded for provider failures).",
        "",
        "## Read this before the numbers",
        "",
        "This table measures **literal fidelity to the sketch**: does the output "
        "contain the same number of each element as was drawn. That is the "
        "classical pipeline's entire job, and it is *not* the model's.",
        "",
        "- The model is prompted to write realistic copy and to produce a polished "
        "page. Merging three sketched lines into one paragraph, or adding a footer, "
        "is the model doing what it was asked - and it counts as error here.",
        "- The model returns HTML without coordinates, so nothing about *where* it "
        "put things can be scored. The IoU results in `results.md` have no "
        "equivalent for it.",
        "- Counts for the model come from regular expressions over its markup "
        "(`rounded-full` for an avatar, for instance), which over- and under-count.",
        "",
        "So a large gap below does not mean the classical pipeline produces a "
        "better web page. It means it is more **faithful and predictable**, which "
        "is a different property, and the one worth claiming.",
        "",
        "| Sample | GT elements | Classical count error | VLM count error | VLM output chars |",
        "|---|---:|---:|---:|---:|",
    ]
    for sample, total, cv_error, vlm_error, chars in rows:
        shown = "excluded" if vlm_error is None else vlm_error
        out.append(f"| {sample} | {total} | {cv_error} | {shown} | {chars or '-'} |")

    out += [""] + error_table("Classical pipeline, summed", cv_total, truth_total)
    out += error_table("Vision-language model, summed", vlm_total, truth_total)

    RESULTS.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"\nwrote {RESULTS}")


if __name__ == "__main__":
    asyncio.run(main())
