"""Find wireframe elements in a cleaned sketch, without a language model.

The notation this reads is the one the prompts describe to the vision models:

    rectangle with an internal X   image placeholder
    wide bar across the top        navigation header
    small rounded box              button
    very wide short box            form input
    horizontal line                line of text
    small circle                   avatar or badge
    box containing other boxes     card or section

The output is a tree of elements with pixel geometry, which `emit.py` turns
into HTML. Nothing here is learned: every decision is a measurement.
"""
from dataclasses import dataclass, field
from typing import List, Optional

import cv2
import numpy as np

# Thresholds are fractions of image size so a 600px sketch and a 1600px photo
# behave the same.
MIN_SIDE_FRAC = 0.012        # ignore specks below this fraction of the long edge
LINE_THICKNESS_FRAC = 0.018  # a stroke thinner than this, and long, is text
# A heading is a line drawn noticeably heavier than the body lines around it.
# Relative, not absolute: an absolute pixel thickness tuned on one pen fails on
# the next one, and on the same sketch photographed at a different distance.
HEADING_WEIGHT_RATIO = 1.3
NAV_TOP_FRAC = 0.18          # a wide bar starting above this is the header
NAV_ASPECT = 5.0
INPUT_ASPECT = 4.5
BUTTON_MAX_HEIGHT_FRAC = 0.13
DIAGONAL_INK_RATIO = 0.45    # fraction of a diagonal that must be ink
IMAGE_MIN_SIDE_FRAC = 0.06   # an X in a small box is a letter, not a placeholder
CIRCULARITY = 0.62
ROW_OVERLAP = 0.5            # vertical overlap needed to call two boxes a row
PROTRUSION_FRAC = 0.06       # a shape reaching this far past its box has a line attached

# A wireframe has tens of elements. Hundreds means a photograph or a texture,
# and nesting that many is quadratic: a noise image took 49 seconds before
# this ceiling existed.
MAX_CONTOURS = 20000
MAX_ELEMENTS = 250


class NotASketch(ValueError):
    """The image is too busy to be a line drawing."""


@dataclass
class Element:
    kind: str
    x: int
    y: int
    w: int
    h: int
    children: List["Element"] = field(default_factory=list)

    @property
    def area(self) -> int:
        return self.w * self.h

    @property
    def box(self) -> tuple:
        return (self.x, self.y, self.w, self.h)

    def contains(self, other: "Element", pad: int = 2) -> bool:
        return (
            self.x - pad <= other.x
            and self.y - pad <= other.y
            and self.x + self.w + pad >= other.x + other.w
            and self.y + self.h + pad >= other.y + other.h
            and self.area > other.area
        )

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "box": list(self.box),
            "children": [c.to_dict() for c in self.children],
        }


def _ink_along(ink: np.ndarray, p0, p1, samples: int = 60) -> float:
    """Fraction of a line segment that lands on a stroke.

    Sampled rather than drawn, with a small neighbourhood per sample so a
    wobbly hand-drawn diagonal still counts.
    """
    h, w = ink.shape
    hits = 0
    for t in np.linspace(0, 1, samples):
        x = int(round(p0[0] + (p1[0] - p0[0]) * t))
        y = int(round(p0[1] + (p1[1] - p0[1]) * t))
        x0, x1 = max(0, x - 2), min(w, x + 3)
        y0, y1 = max(0, y - 2), min(h, y + 3)
        if y0 < y1 and x0 < x1 and ink[y0:y1, x0:x1].any():
            hits += 1
    return hits / samples


def _has_crossed_diagonals(ink: np.ndarray, box) -> bool:
    """True when both corner-to-corner diagonals are drawn: an image placeholder."""
    x, y, w, h = box
    if w < 30 or h < 30:
        return False
    tl, tr, br, bl = (x, y), (x + w, y), (x + w, y + h), (x, y + h)
    return (
        _ink_along(ink, tl, br) > DIAGONAL_INK_RATIO
        and _ink_along(ink, tr, bl) > DIAGONAL_INK_RATIO
    )


def _outer_contours(ink: np.ndarray):
    """Contours at even depth in the hierarchy, each with the box its holes span.

    A drawn outline produces two contours: the outside of the stroke and the
    hole it encloses. Even depths are the outsides, so this yields one contour
    per drawn shape while still descending into nested boxes. The holes are
    kept as one bounding box: that is the shape's interior, which a line
    attached to the outside does not change.
    """
    contours, hierarchy = cv2.findContours(ink, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return []
    if len(contours) > MAX_CONTOURS:
        raise NotASketch(
            "This image is too detailed to be a wireframe. Use a line drawing: "
            "dark strokes on a plain background."
        )
    hierarchy = hierarchy[0]

    depth = [0] * len(contours)
    for i in range(len(contours)):
        parent, d = hierarchy[i][3], 0
        while parent != -1:
            d += 1
            parent = hierarchy[parent][3]
        depth[i] = d

    interiors: dict = {}
    for i, contour in enumerate(contours):
        parent = hierarchy[i][3]
        if depth[i] % 2 == 1 and parent != -1:
            x, y, w, h = cv2.boundingRect(contour)
            if parent in interiors:
                px0, py0, px1, py1 = interiors[parent]
                interiors[parent] = (min(px0, x), min(py0, y), max(px1, x + w), max(py1, y + h))
            else:
                interiors[parent] = (x, y, x + w, y + h)
    return [(c, interiors.get(i)) for i, c in enumerate(contours) if depth[i] % 2 == 0]


def _as_contour(x0, y0, x1, y1) -> np.ndarray:
    return np.array([[[x0, y0]], [[x1, y0]], [[x1, y1]], [[x0, y1]]], dtype=np.int32)


def _split_attached_lines(contour, interior, ink: np.ndarray, shape) -> list:
    """Separate a box from a stroke that touches it.

    A line of text drawn up to the edge of a box joins it into one contour,
    whose bounding box is then neither the box nor the line. The interior is
    unaffected, so where the outline reaches well beyond it on one side, the
    box is taken from the interior and whatever ink lies beyond becomes a
    shape of its own.
    """
    if interior is None:
        return [contour]
    img_h, img_w = shape
    x, y, w, h = cv2.boundingRect(contour)
    ix0, iy0, ix1, iy1 = interior
    # The interior has to be a box worth the name. A pen line drawn twice has
    # slivers between its two passes, and those are holes too.
    if min(ix1 - ix0, iy1 - iy0) < max(img_h, img_w) * MIN_SIDE_FRAC * 2:
        return [contour]
    reach = (ix0 - x, iy0 - y, (x + w) - ix1, (y + h) - iy1)       # left, top, right, bottom
    limits = (img_w * PROTRUSION_FRAC, img_h * PROTRUSION_FRAC) * 2
    if not any(r > limit for r, limit in zip(reach, limits)):
        return [contour]

    stroke = max(2, min(r for r in reach if r >= 0) if any(r >= 0 for r in reach) else 2)
    stroke = min(stroke, 12)
    bx0, by0 = max(x, ix0 - stroke), max(y, iy0 - stroke)
    bx1, by1 = min(x + w, ix1 + stroke), min(y + h, iy1 + stroke)
    parts = [_as_contour(bx0, by0, bx1, by1)]

    own = np.zeros(ink.shape, np.uint8)                 # only this shape's ink
    cv2.drawContours(own, [contour], -1, 255, -1)
    own = cv2.bitwise_and(own, ink)
    own[by0:by1 + 1, bx0:bx1 + 1] = 0
    for strip in (
        (x, y, bx0, y + h), (bx1, y, x + w, y + h), (x, y, x + w, by0), (x, by1, x + w, y + h)
    ):
        sx0, sy0, sx1, sy1 = strip
        ys, xs = np.nonzero(own[sy0:sy1, sx0:sx1])
        if len(xs):
            parts.append(_as_contour(
                sx0 + int(xs.min()), sy0 + int(ys.min()), sx0 + int(xs.max()), sy0 + int(ys.max())
            ))
            own[sy0:sy1, sx0:sx1] = 0                    # corners belong to one strip only
    return parts


def _classify(contour, ink: np.ndarray, shape) -> Optional[Element]:
    """Measure one contour and name it, or return None if it is noise."""
    img_h, img_w = shape
    long_edge = max(img_h, img_w)
    x, y, w, h = cv2.boundingRect(contour)

    if max(w, h) < long_edge * MIN_SIDE_FRAC:
        return None

    # A vertical stroke is a divider or a margin rule, not content.
    if w < img_w * LINE_THICKNESS_FRAC and h > 3 * w:
        return None

    aspect = w / max(h, 1)
    perimeter = cv2.arcLength(contour, True)
    area = cv2.contourArea(contour)
    circularity = (4 * np.pi * area / (perimeter ** 2)) if perimeter else 0

    # A line of text: long, and thinner than any box would be. Whether it is a
    # heading is decided afterwards, against the other lines in the sketch.
    if h < img_h * LINE_THICKNESS_FRAC and aspect > 3:
        return Element("text", x, y, w, h)

    # A small round blob: avatar or badge.
    if circularity > CIRCULARITY and 0.7 < aspect < 1.4 and max(w, h) < long_edge * 0.12:
        return Element("avatar", x, y, w, h)

    if (
        min(w, h) > long_edge * IMAGE_MIN_SIDE_FRAC
        and _has_crossed_diagonals(ink, (x, y, w, h))
    ):
        return Element("image", x, y, w, h)

    if aspect >= NAV_ASPECT and y < img_h * NAV_TOP_FRAC:
        return Element("nav", x, y, w, h)

    if aspect >= INPUT_ASPECT:
        return Element("input", x, y, w, h)

    if h < img_h * BUTTON_MAX_HEIGHT_FRAC and 1.1 <= aspect <= 4.5 and w < img_w * 0.35:
        return Element("button", x, y, w, h)

    return Element("card", x, y, w, h)


def _nest(elements: List[Element]) -> List[Element]:
    """Turn a flat list into a tree: each element goes under its tightest container."""
    ordered = sorted(elements, key=lambda e: e.area, reverse=True)
    roots: List[Element] = []
    for element in ordered:
        parent = None
        for candidate in ordered:
            if candidate is element or not candidate.contains(element):
                continue
            if parent is None or candidate.area < parent.area:
                parent = candidate
        (parent.children if parent else roots).append(element)
    return roots


def _sort_reading_order(elements: List[Element]) -> None:
    """Sort siblings top-to-bottom, then left-to-right within a row."""
    for element in elements:
        _sort_reading_order(element.children)
    elements.sort(key=lambda e: (e.y, e.x))


def group_rows(siblings: List[Element]) -> List[List[Element]]:
    """Group siblings that overlap vertically: that is a row, and 2+ is a grid."""
    rows: List[List[Element]] = []
    for element in sorted(siblings, key=lambda e: (e.y, e.x)):
        for row in rows:
            top = max(row[0].y, element.y)
            bottom = min(row[0].y + row[0].h, element.y + element.h)
            overlap = max(0, bottom - top)
            if overlap > ROW_OVERLAP * min(row[0].h, element.h):
                row.append(element)
                break
        else:
            rows.append([element])
    for row in rows:
        row.sort(key=lambda e: e.x)
    return rows


# Handwriting inside a control is its label, not structure: the strokes of
# "Log in" are not three boxes and a circle.
LABELLED = {"nav", "button", "input", "image", "text", "heading", "avatar"}


def _drop_label_strokes(nodes: List[Element]) -> None:
    for node in nodes:
        if node.kind in LABELLED:
            node.children = []
        else:
            _drop_label_strokes(node.children)


def any_reachable(roots: List[Element], target: Element) -> bool:
    """True if target is still in the tree (it was not dropped as a label stroke)."""
    for node in roots:
        if node is target or any_reachable(node.children, target):
            return True
    return False


def _promote_headings(elements: List[Element]) -> None:
    """Relabel the heavier lines as headings, relative to the sketch's own pen.

    Pen weight is how a sketch marks emphasis, but only in comparison: the
    median line is body copy, and anything clearly heavier is a heading. With
    every line the same weight there is nothing to promote.
    """
    lines = [e for e in elements if e.kind == "text"]
    if len(lines) < 2:
        return
    median = float(np.median([e.h for e in lines]))
    for line in lines:
        if line.h >= median * HEADING_WEIGHT_RATIO:
            line.kind = "heading"


def detect_elements(binary: np.ndarray) -> List[Element]:
    """Cleaned sketch (black strokes on white) in, element tree out."""
    ink = cv2.bitwise_not(binary)
    elements = []
    for outline, interior in _outer_contours(ink):
        for contour in _split_attached_lines(outline, interior, ink, binary.shape):
            element = _classify(contour, ink, binary.shape)
            if element is not None:
                elements.append(element)
    if len(elements) > MAX_ELEMENTS:
        raise NotASketch(
            f"Found {len(elements)} shapes, far more than a wireframe has. Use a line "
            "drawing on a plain background rather than a photograph or textured paper."
        )

    # An image placeholder's X produces contours of its own; drop anything
    # sitting inside one, since the X is notation, not content.
    images = [e for e in elements if e.kind == "image"]
    elements = [
        e for e in elements
        if e.kind == "image" or not any(img.contains(e) for img in images)
    ]

    roots = _nest(elements)
    _drop_label_strokes(roots)
    _promote_headings([e for e in elements if any_reachable(roots, e)])
    _sort_reading_order(roots)
    return roots


def scene_graph(binary: np.ndarray) -> dict:
    """Detection result as plain JSON, for the API and the evaluation harness."""
    roots = detect_elements(binary)

    def walk(nodes):
        for node in nodes:
            yield node
            yield from walk(node.children)

    flat = list(walk(roots))
    counts: dict = {}
    for element in flat:
        counts[element.kind] = counts.get(element.kind, 0) + 1

    height, width = binary.shape
    return {
        "width": int(width),
        "height": int(height),
        "counts": counts,
        "elements": [r.to_dict() for r in roots],
    }
