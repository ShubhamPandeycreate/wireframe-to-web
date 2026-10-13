"""Build a labelled wireframe dataset.

Sketches are drawn programmatically, so every element's box and class are known
exactly: no hand annotation, and no annotator disagreement to argue about. The
strokes are jittered and double-passed to imitate a pen, and each sketch is also
rendered as a "photo" — warped onto a desk under uneven light — so the same
ground truth can score both the flat and the photographed condition.

    python -m eval.generate_dataset --count 30
"""
import argparse
import json
import math
import random
from pathlib import Path

import cv2
import numpy as np

CANVAS = 1024
INK = (24, 26, 32)
PAPER = (252, 251, 248)

DATA_DIR = Path(__file__).resolve().parent / "dataset"


class Sketcher:
    """Draws wireframe elements with a hand-drawn wobble, recording each box."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.image = np.full((CANVAS, CANVAS, 3), PAPER, np.uint8)
        self.truth: list[dict] = []

    # -- strokes ---------------------------------------------------------
    def _jitter(self, point, amount=1.6):
        return (
            point[0] + self.rng.uniform(-amount, amount),
            point[1] + self.rng.uniform(-amount, amount),
        )

    def line(self, a, b, width=3):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        segments = max(2, int(length / 55))
        for _ in range(2):  # two passes, as a pen leaves
            points = []
            for i in range(segments + 1):
                t = i / segments
                p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                points.append(self._jitter(p) if 0 < i < segments else self._jitter(p, 2.2))
            cv2.polylines(
                self.image, [np.int32(points)], False, INK, width, cv2.LINE_AA
            )

    def rect(self, x, y, w, h, width=3):
        self.line((x, y), (x + w, y), width)
        self.line((x + w, y), (x + w, y + h), width)
        self.line((x + w, y + h), (x, y + h), width)
        self.line((x, y + h), (x, y), width)

    def circle(self, cx, cy, r, width=3):
        points = [
            self._jitter((cx + r * math.cos(2 * math.pi * i / 36),
                          cy + r * math.sin(2 * math.pi * i / 36)), 1.2)
            for i in range(37)
        ]
        cv2.polylines(self.image, [np.int32(points)], True, INK, width, cv2.LINE_AA)

    # -- elements --------------------------------------------------------
    def _ink_mask(self):
        return (self.image < 200).any(axis=2)

    def measured(self, kind, draw):
        """Run a drawing call and label the ink it actually produced.

        Recording nominal geometry understates a stroke: a 3px pen drawn twice
        with jitter covers 7-8px. Labels that thin can never reach IoU 0.5
        against a detection of the real ink, which would score the detector for
        the dataset's own bookkeeping.
        """
        before = self._ink_mask()
        draw()
        changed = self._ink_mask() & ~before
        ys, xs = np.nonzero(changed)
        if len(xs) == 0:
            return
        x, y = int(xs.min()), int(ys.min())
        self.truth.append(
            {"kind": kind, "box": [x, y, int(xs.max()) - x + 1, int(ys.max()) - y + 1]}
        )

    def nav(self, x, y, w, h):
        self.measured("nav", lambda: self.rect(x, y, w, h))
        self.circle(x + 40, y + h / 2, 18)
        self.line((x + 0.55 * w, y + h / 2), (x + 0.68 * w, y + h / 2), 2)
        self.rect(x + 0.78 * w, y + 0.2 * h, 0.17 * w, 0.6 * h)

    def heading(self, x, y, w):
        self.measured("heading", lambda: self.line((x, y), (x + w, y), 7))

    def text(self, x, y, w):
        self.measured("text", lambda: self.line((x, y), (x + w, y), 3))

    def button(self, x, y, w, h):
        self.measured("button", lambda: self.rect(x, y, w, h))

    def input_box(self, x, y, w, h):
        self.measured("input", lambda: self.rect(x, y, w, h))

    def image_box(self, x, y, w, h):
        def draw():
            self.rect(x, y, w, h)
            self.line((x, y), (x + w, y + h), 3)
            self.line((x + w, y), (x, y + h), 3)

        self.measured("image", draw)

    def avatar(self, cx, cy, r):
        self.measured("avatar", lambda: self.circle(cx, cy, r))

    def card(self, x, y, w, h, with_avatar=True, lines=3):
        self.measured("card", lambda: self.rect(x, y, w, h))
        if with_avatar:
            self.avatar(x + 45, y + 50, 22)
        top = y + (95 if with_avatar else 40)
        for i in range(lines):
            self.text(x + 25, top + i * 34, w - 50 - self.rng.randint(0, 60))


def compose(rng: random.Random) -> Sketcher:
    """One random but plausible page layout."""
    s = Sketcher(rng)
    y = rng.randint(45, 70)

    s.nav(55, y, CANVAS - 110, rng.randint(70, 90))
    y += 150

    hero_has_image = rng.random() < 0.75
    text_width = 480 if hero_has_image else 820
    s.heading(78, y + 40, text_width - rng.randint(0, 80))
    s.heading(78, y + 90, text_width - rng.randint(60, 180))
    for i in range(rng.randint(2, 3)):
        s.text(78, y + 150 + i * 34, text_width - rng.randint(20, 150))

    button_y = y + 270
    s.button(78, button_y, rng.randint(150, 200), rng.randint(55, 70))
    if rng.random() < 0.6:
        s.button(300, button_y, rng.randint(140, 180), rng.randint(55, 70))

    if hero_has_image:
        s.image_box(610, y + 20, 360, rng.randint(240, 300))

    y = button_y + 110

    columns = rng.choice([2, 3, 3])
    gap = 30
    card_w = (CANVAS - 110 - gap * (columns - 1)) // columns
    card_h = rng.randint(230, 270)
    for i in range(columns):
        s.card(55 + i * (card_w + gap), y, card_w, card_h,
               with_avatar=rng.random() < 0.8, lines=rng.randint(2, 3))

    y += card_h + 55
    if y + 80 < CANVAS - 40:
        s.input_box(55, y, rng.randint(520, 600), rng.randint(60, 72))
        s.button(700, y, rng.randint(200, 260), rng.randint(60, 72))
    return s


def camera_view(rng: random.Random, width: int, height: int) -> np.ndarray:
    """Where the sheet's corners land in a photo taken by a pinhole camera.

    The sheet is tilted in 3D and projected with square pixels and the
    principal point at the image centre, as a phone camera has. Nudging four
    corners at random would also give a homography, but not necessarily one any
    such camera could produce, and the aspect-ratio recovery is only meaningful
    against views that could really occur.
    """
    pitch = math.radians(rng.uniform(8, 32)) * rng.choice([-1, 1])
    yaw = math.radians(rng.uniform(4, 24)) * rng.choice([-1, 1])
    roll = math.radians(rng.uniform(-6, 6))
    focal = rng.uniform(0.9, 1.3) * width

    cx, sx = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cz, sz = math.cos(roll), math.sin(roll)
    rotation = (
        np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    )
    # A unit square sheet, corners in the order tl, tr, br, bl.
    sheet = np.array([[-0.5, -0.5, 0], [0.5, -0.5, 0], [0.5, 0.5, 0], [-0.5, 0.5, 0]])
    points = sheet @ rotation.T

    # Step the camera back until the whole sheet is in frame with a margin.
    distance = 1.2 * focal / min(width, height)
    while True:
        z = points[:, 2] + distance
        u = focal * points[:, 0] / z + width / 2
        v = focal * points[:, 1] / z + height / 2
        if u.min() > 50 and u.max() < width - 50 and v.min() > 50 and v.max() < height - 50:
            return np.float32(np.stack([u, v], axis=1))
        distance *= 1.05


def photograph(sketch: np.ndarray, truth: list[dict], rng: random.Random):
    """Render the sketch as a phone photo and warp the ground truth with it."""
    W, H = 1500, 1200
    desk = np.full((H, W, 3), (118, 126, 140), np.uint8)

    corners = camera_view(rng, W, H)
    src = np.float32([[0, 0], [CANVAS, 0], [CANVAS, CANVAS], [0, CANVAS]])
    matrix = cv2.getPerspectiveTransform(src, corners)
    photo = cv2.warpPerspective(
        sketch, matrix, (W, H), borderMode=cv2.BORDER_TRANSPARENT, dst=desk
    )

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    light = 1.3 - 0.45 * (xx / W) - 0.2 * (yy / H)
    photo = np.clip(photo.astype(np.float32) * light[..., None], 0, 255).astype(np.uint8)
    photo = cv2.GaussianBlur(photo, (3, 3), 0)
    noise = rng.randint(0, 2 ** 31) % 10000
    generator = np.random.default_rng(noise)
    photo = np.clip(
        photo.astype(np.int16) + generator.integers(-8, 8, photo.shape), 0, 255
    ).astype(np.uint8)

    # Carry the boxes through the same homography so labels still line up.
    warped_truth = []
    for item in truth:
        x, y, w, h = item["box"]
        pts = np.float32([[[x, y]], [[x + w, y]], [[x + w, y + h]], [[x, y + h]]])
        out = cv2.perspectiveTransform(pts, matrix).reshape(4, 2)
        nx, ny = out[:, 0].min(), out[:, 1].min()
        warped_truth.append({
            "kind": item["kind"],
            "box": [int(nx), int(ny), int(out[:, 0].max() - nx), int(out[:, 1].max() - ny)],
        })
    return photo, warped_truth, matrix


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=40)
    parser.add_argument("--dev", type=int, default=10,
                        help="first N samples are the dev split used for tuning")
    parser.add_argument("--seed", type=int, default=20261013)
    args = parser.parse_args()

    flat_dir = DATA_DIR / "flat"
    photo_dir = DATA_DIR / "photo"
    for directory in (flat_dir, photo_dir):
        directory.mkdir(parents=True, exist_ok=True)

    index = []
    for i in range(args.count):
        rng = random.Random(args.seed + i)
        sketch = compose(rng)
        name = f"sketch_{i:03d}"

        cv2.imwrite(str(flat_dir / f"{name}.png"), sketch.image)
        (flat_dir / f"{name}.json").write_text(
            json.dumps({"image": f"{name}.png", "elements": sketch.truth}, indent=1)
        )

        photo, photo_truth, homography = photograph(sketch.image, sketch.truth, rng)
        cv2.imwrite(str(photo_dir / f"{name}.jpg"), photo,
                    [cv2.IMWRITE_JPEG_QUALITY, 85])
        (photo_dir / f"{name}.json").write_text(
            json.dumps({
                "image": f"{name}.jpg",
                "elements": photo_truth,
                # Labels in the flat frame plus this matrix let the evaluator
                # follow the pixels exactly through the pipeline's own warp.
                "homography": homography.tolist(),
            }, indent=1)
        )
        index.append(name)

    (DATA_DIR / "index.json").write_text(json.dumps({
        "samples": index,
        "dev": index[:args.dev],
        "test": index[args.dev:],
    }, indent=1))
    counts: dict = {}
    for name in index:
        for item in json.loads((flat_dir / f"{name}.json").read_text())["elements"]:
            counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    print(f"wrote {len(index)} sketches (flat + photo) to {DATA_DIR}")
    print(f"split: {args.dev} dev for tuning, {len(index) - args.dev} held out for test")
    print("ground-truth elements:", counts)


if __name__ == "__main__":
    main()
