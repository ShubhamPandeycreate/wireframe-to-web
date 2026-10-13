"""Every intermediate image the classical pipeline produces, in order.

This calls the same functions the engine does rather than re-implementing
them, so what it shows is what actually ran: if a stage misbehaves on a photo,
this is where it becomes visible.
"""
import base64
from typing import List

import cv2
import numpy as np

from .detect import Element, detect_elements
from .preprocess import (
    binarize_strokes,
    find_page_quad,
    load_working_image,
    page_edges,
    warp_to_rectangle,
)

# Longest edge of the images sent to the browser; the pipeline itself works
# larger, but six full-size images would be megabytes of JSON.
DISPLAY_EDGE = 900

# BGR, one colour per element kind, used for the boxes and the legend alike.
KIND_COLOURS = {
    "nav": (180, 80, 20),
    "heading": (30, 30, 200),
    "text": (150, 150, 150),
    "button": (40, 140, 40),
    "input": (160, 120, 0),
    "image": (150, 40, 150),
    "card": (200, 110, 30),
    "avatar": (20, 130, 220),
}


def _encode(image: np.ndarray) -> str:
    scale = DISPLAY_EDGE / max(image.shape[:2])
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    # Photographs compress far better as JPEG; line art stays crisp as PNG.
    photographic = image.ndim == 3 and len(np.unique(image[::8, ::8])) > 16
    extension, mime = (".jpg", "image/jpeg") if photographic else (".png", "image/png")
    ok, encoded = cv2.imencode(extension, image)
    if not ok:
        raise ValueError("Stage image could not be encoded")
    return f"data:{mime};base64," + base64.b64encode(encoded.tobytes()).decode()


def _draw_detections(binary: np.ndarray, roots: List[Element]) -> np.ndarray:
    canvas = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
    thickness = max(2, binary.shape[1] // 400)

    def walk(nodes):
        for node in nodes:
            colour = KIND_COLOURS.get(node.kind, (0, 0, 0))
            cv2.rectangle(
                canvas, (node.x, node.y), (node.x + node.w, node.y + node.h),
                colour, thickness,
            )
            walk(node.children)

    walk(roots)
    return canvas


def _count(roots: List[Element]) -> dict:
    counts: dict = {}

    def walk(nodes):
        for node in nodes:
            counts[node.kind] = counts.get(node.kind, 0) + 1
            walk(node.children)

    walk(roots)
    return counts


def pipeline_stages(image_bytes: bytes) -> dict:
    """Run the pipeline on one image and return each stage as a picture."""
    image = load_working_image(image_bytes)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    stages = [{
        "name": "Input",
        "caption": f"As uploaded, resized to a {max(image.shape[:2])}px working edge.",
        "image": _encode(image),
    }]

    stages.append({
        "name": "Edges",
        "caption": "Gaussian blur, Canny, then a dilation so the sheet's outline closes.",
        "image": _encode(page_edges(gray)),
    })

    quad = find_page_quad(gray)
    if quad is not None:
        outlined = image.copy()
        cv2.polylines(
            outlined, [quad.astype(np.int32)], True, (40, 200, 40),
            max(3, image.shape[1] // 250),
        )
        stages.append({
            "name": "Page found",
            "caption": "The largest convex four-sided contour covering 25-95% of the frame.",
            "image": _encode(outlined),
        })
        flat = warp_to_rectangle(image, quad)
        stages.append({
            "name": "Flattened",
            "caption": "Perspective transform from those four corners to a rectangle.",
            "image": _encode(flat),
        })
        gray = cv2.cvtColor(flat, cv2.COLOR_BGR2GRAY)
    else:
        stages.append({
            "name": "No page found",
            "caption": (
                "No sheet outline in the frame, so nothing is flattened. Expected "
                "for a drawing made on the canvas or a photo cropped to the sketch."
            ),
            "image": None,
        })

    binary = binarize_strokes(gray)
    stages.append({
        "name": "Binarised",
        "caption": "Lighting gradient divided out, then an adaptive Gaussian threshold.",
        "image": _encode(binary),
    })

    roots = detect_elements(binary)
    counts = _count(roots)
    stages.append({
        "name": "Detected",
        "caption": "Contours classified by measurement; one colour per element kind.",
        "image": _encode(_draw_detections(binary, roots)),
    })

    # BGR to the #rrggbb the browser wants, only for kinds actually present.
    legend = {
        kind: "#{:02x}{:02x}{:02x}".format(*KIND_COLOURS[kind][::-1])
        for kind in KIND_COLOURS if kind in counts
    }
    return {
        "stages": stages,
        "counts": counts,
        "legend": legend,
        "page_detected": quad is not None,
    }
