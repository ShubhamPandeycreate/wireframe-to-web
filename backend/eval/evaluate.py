"""Score the classical detector against the labelled dataset.

Predictions are matched to ground truth greedily by IoU within the same class,
which is the standard detection protocol. Everything unmatched is a false
positive or a miss, and both are reported: a detector that finds nothing has
perfect precision, so recall has to be read alongside it.

    python -m eval.evaluate                 # every condition, writes results.md
    python -m eval.evaluate --condition flat
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from app.services.detect import detect_elements
from app.services.preprocess import (
    WORKING_EDGE,
    binarize_strokes,
    enhance_to_binary,
    estimate_aspect_ratio,
    find_page_quad,
    load_working_image,
    page_transform,
    side_length_ratio,
)

DATA_DIR = Path(__file__).resolve().parent / "dataset"
RESULTS = Path(__file__).resolve().parent / "results.md"
IOU_MATCH = 0.5

CLASSES = ["nav", "heading", "text", "button", "input", "image", "card", "avatar"]


def iou(a, b) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    overlap = max(0, x1 - x0) * max(0, y1 - y0)
    if overlap == 0:
        return 0.0
    return overlap / (aw * ah + bw * bh - overlap)


def flatten(elements):
    for element in elements:
        yield element
        yield from flatten(element.children)


def match(truth, predictions):
    """Greedy IoU matching within a class. Returns matches and what was left."""
    matches, used = [], set()
    pairs = []
    for ti, gt in enumerate(truth):
        for pi, pred in enumerate(predictions):
            if pred.kind != gt["kind"]:
                continue
            score = iou(gt["box"], pred.box)
            if score >= IOU_MATCH:
                pairs.append((score, ti, pi))
    for score, ti, pi in sorted(pairs, reverse=True):
        if any(m[1] == ti for m in matches) or pi in used:
            continue
        matches.append((score, ti, pi))
        used.add(pi)
    missed = [t for i, t in enumerate(truth) if not any(m[1] == i for m in matches)]
    spurious = [p for i, p in enumerate(predictions) if i not in used]
    return matches, missed, spurious


def _pipeline_matrix(image_bytes: bytes, warp: bool):
    """The mapping the pipeline applies, so labels can follow the pixels.

    Perspective correction moves the detections into the flattened page frame
    while the labels are still in the photo frame. Scoring one against the
    other measures nothing, so the labels go through the same resize and
    homography the pipeline used.
    """
    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    scale = min(1.0, WORKING_EDGE / max(image.shape[:2]))
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    matrix = np.eye(3, dtype="float32")
    if warp:
        quad = find_page_quad(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
        if quad is not None:
            matrix, _ = page_transform(quad, image.shape)
    resize = np.array([[scale, 0, 0], [0, scale, 0], [0, 0, 1]], dtype="float32")
    return matrix @ resize


def _move_box(box, matrix):
    """Map one labelled box through a homography, as an axis-aligned box."""
    x, y, w, h = box
    corners = np.float32([[[x, y]], [[x + w, y]], [[x + w, y + h]], [[x, y + h]]])
    out = cv2.perspectiveTransform(corners, matrix).reshape(4, 2)
    nx, ny = out[:, 0].min(), out[:, 1].min()
    return [int(nx), int(ny), int(out[:, 0].max() - nx), int(out[:, 1].max() - ny)]


def prepare(path: Path, condition: str, **options):
    """Load a sample, preprocess it, and return the matrix labels must follow."""
    if condition == "flat":
        gray = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        return binarize_strokes(gray, **options), np.eye(3, dtype="float32")
    image_bytes = path.read_bytes()
    binary, _ = enhance_to_binary(image_bytes, **options)
    return binary, _pipeline_matrix(image_bytes, options.get("warp", True))


def run_condition(name: str, condition: str, split: str = "test", **options) -> dict:
    """Score one pipeline configuration over one split of the dataset."""
    directory = DATA_DIR / ("flat" if condition == "flat" else "photo")
    index = json.loads((DATA_DIR / "index.json").read_text())
    samples = index.get(split, index["samples"])

    tp = defaultdict(int)
    fp = defaultdict(int)
    fn = defaultdict(int)
    ious = []
    confusion = defaultdict(lambda: defaultdict(int))

    for sample in samples:
        label = json.loads((directory / f"{sample}.json").read_text())
        image_path = directory / label["image"]
        binary, pipeline = prepare(image_path, condition, **options)
        predictions = list(flatten(detect_elements(binary)))

        # Labels always start flat, then follow the pixels: first the camera
        # homography the dataset applied, then whatever the pipeline did.
        if condition == "flat":
            source = label["elements"]
            matrix = pipeline
        else:
            source = json.loads(
                (DATA_DIR / "flat" / f"{sample}.json").read_text()
            )["elements"]
            matrix = pipeline @ np.array(label["homography"], dtype="float32")
        truth = [
            {"kind": item["kind"], "box": _move_box(item["box"], matrix)}
            for item in source
        ]
        matches, missed, spurious = match(truth, predictions)
        for score, ti, pi in matches:
            kind = truth[ti]["kind"]
            tp[kind] += 1
            ious.append(score)
            confusion[kind][kind] += 1
        for item in missed:
            fn[item["kind"]] += 1
            # what, if anything, did the detector put there instead?
            overlaps = [
                (iou(item["box"], p.box), p.kind) for p in predictions
            ]
            best = max(overlaps, default=(0, None))
            confusion[item["kind"]]["missed" if best[0] < 0.3 else best[1]] += 1
        for pred in spurious:
            fp[pred.kind] += 1

    rows = {}
    for kind in CLASSES:
        precision = tp[kind] / (tp[kind] + fp[kind]) if tp[kind] + fp[kind] else 0.0
        recall = tp[kind] / (tp[kind] + fn[kind]) if tp[kind] + fn[kind] else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        rows[kind] = {
            "tp": tp[kind], "fp": fp[kind], "fn": fn[kind],
            "precision": precision, "recall": recall, "f1": f1,
        }

    total_tp = sum(tp.values())
    total_fp = sum(fp.values())
    total_fn = sum(fn.values())
    micro_p = total_tp / (total_tp + total_fp) if total_tp + total_fp else 0.0
    micro_r = total_tp / (total_tp + total_fn) if total_tp + total_fn else 0.0
    return {
        "name": name,
        "condition": condition,
        "per_class": rows,
        "micro_precision": micro_p,
        "micro_recall": micro_r,
        "micro_f1": (2 * micro_p * micro_r / (micro_p + micro_r)) if micro_p + micro_r else 0.0,
        "mean_iou": float(np.mean(ious)) if ious else 0.0,
        "confusion": {k: dict(v) for k, v in confusion.items()},
    }


def aspect_recovery(split: str) -> dict:
    """How close the flattened sheet's proportions are to the truth.

    Every sketch is drawn on a square canvas, so the true width / height is
    exactly 1. Compared: the ratio of the detected quadrilateral's side
    lengths, and the pinhole-model estimate the pipeline actually uses.
    """
    index = json.loads((DATA_DIR / "index.json").read_text())
    samples = index.get(split, index["samples"])
    naive, corrected = [], []
    for sample in samples:
        image = load_working_image((DATA_DIR / "photo" / f"{sample}.jpg").read_bytes())
        quad = find_page_quad(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
        if quad is None:
            continue
        naive.append(abs(side_length_ratio(quad) - 1.0))
        corrected.append(abs(estimate_aspect_ratio(quad, image.shape) - 1.0))
    return {
        "samples": len(samples),
        "naive": np.array(naive),
        "corrected": np.array(corrected),
    }


def aspect_section(split: str) -> list:
    aspect = aspect_recovery(split)
    lines = [
        "",
        "## Aspect ratio recovery",
        "",
        f"The sheet was found in {len(aspect['naive'])} of {aspect['samples']} "
        "photographs. Its true width / height is 1.000; the error is the absolute "
        "difference from that.",
        "",
        "| Estimate | Mean error | 95th percentile | Worst |",
        "|---|---:|---:|---:|",
    ]
    for label, key in (
        ("Side lengths of the quadrilateral", "naive"),
        ("Pinhole model (used by the pipeline)", "corrected"),
    ):
        values = aspect[key]
        if len(values):
            lines.append(
                f"| {label} | {values.mean():.3f} | "
                f"{np.percentile(values, 95):.3f} | {values.max():.3f} |"
            )
    if len(aspect["naive"]):
        print(
            f"  aspect error: side lengths {aspect['naive'].mean():.3f}, "
            f"pinhole {aspect['corrected'].mean():.3f}"
        )
    return lines


def per_class_table(result: dict) -> str:
    lines = [
        "| Class | GT | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for kind in CLASSES:
        row = result["per_class"][kind]
        gt = row["tp"] + row["fn"]
        lines.append(
            f"| {kind} | {gt} | {row['tp']} | {row['fp']} | {row['fn']} | "
            f"{row['precision']:.3f} | {row['recall']:.3f} | {row['f1']:.3f} |"
        )
    lines.append(
        f"| **overall** | | | | | **{result['micro_precision']:.3f}** | "
        f"**{result['micro_recall']:.3f}** | **{result['micro_f1']:.3f}** |"
    )
    return "\n".join(lines)


CONDITIONS = [
    ("Flat sketch, full pipeline", "flat", {}),
    ("Photo, full pipeline", "photo", {}),
    ("Photo, no perspective correction", "photo", {"warp": False}),
    ("Photo, Otsu instead of adaptive threshold", "photo", {"adaptive": False}),
    ("Photo, plus 3x3 median denoise", "photo", {"denoise": True}),
    ("Photo, plus morphological closing of the ink", "photo", {"close": True}),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", choices=["all", "flat", "photo"], default="all")
    parser.add_argument("--split", choices=["test", "dev", "samples"], default="test",
                        help="test is held out; thresholds were chosen on dev")
    args = parser.parse_args()

    selected = CONDITIONS
    if args.condition == "flat":
        selected = [c for c in CONDITIONS if c[1] == "flat"]
    elif args.condition == "photo":
        selected = [c for c in CONDITIONS if c[1] == "photo"]

    results = []
    for name, condition, options in selected:
        print(f"running: {name} ...", flush=True)
        results.append(run_condition(name, condition, split=args.split, **options))

    index = json.loads((DATA_DIR / "index.json").read_text())
    sample_count = len(index.get(args.split, index["samples"]))
    out = [
        "# Detection results",
        "",
        f"Classical pipeline on the **{args.split}** split: {sample_count} labelled "
        f"sketches, matched at IoU >= {IOU_MATCH}. The detector was developed "
        f"against the separate dev split; nothing was fitted to this one.",
        "",
        "## Ablation",
        "",
        "| Pipeline | Precision | Recall | F1 | mean IoU |",
        "|---|---:|---:|---:|---:|",
    ]
    for result in results:
        out.append(
            f"| {result['name']} | {result['micro_precision']:.3f} | "
            f"{result['micro_recall']:.3f} | {result['micro_f1']:.3f} | "
            f"{result['mean_iou']:.3f} |"
        )

    for result in results:
        out += ["", f"## {result['name']}", "", per_class_table(result)]

    baseline = results[0]
    out += ["", "## Confusion for the flat condition", "",
            "What the detector produced where it missed a labelled element.", "",
            "| Ground truth | Predicted | Count |", "|---|---|---:|"]
    for truth_kind, predictions in sorted(baseline["confusion"].items()):
        for predicted_kind, count in sorted(
            predictions.items(), key=lambda kv: -kv[1]
        ):
            if predicted_kind != truth_kind:
                out.append(f"| {truth_kind} | {predicted_kind} | {count} |")

    if args.condition != "flat":
        out += aspect_section(args.split)

    RESULTS.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"\nwrote {RESULTS}")
    for result in results:
        print(
            f"  {result['name']:45s} P={result['micro_precision']:.3f} "
            f"R={result['micro_recall']:.3f} F1={result['micro_f1']:.3f}"
        )


if __name__ == "__main__":
    main()
