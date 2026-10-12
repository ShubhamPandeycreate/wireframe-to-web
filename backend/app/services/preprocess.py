"""Turn a photo of a paper wireframe into a clean, flat sketch.

A phone photo arrives skewed, unevenly lit and full of desk around the edges.
The vision models cope far better with a flat, high-contrast drawing, so this
does what a document scanner does: find the sheet, warp it to a rectangle, then
reduce it to black strokes on white.

Every stage degrades gracefully. If no page is found the image is still
cleaned, because a cropped photo or an on-screen drawing has no page to find.
"""
import logging

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Long edge the pipeline works at. Big enough to keep thin pen strokes, small
# enough that contour finding stays fast on a phone-sized photo.
WORKING_EDGE = 1600

# A detected page must cover at least this much of the frame to be believed;
# below it, the "page" is usually a picture frame or a laptop in the background.
MIN_PAGE_AREA_RATIO = 0.25

# A "page" filling virtually the whole frame is the frame itself, which is what
# edge detection returns for a textured or already-cropped image. Warping it is
# a no-op, and reporting it as a detected page would be a lie to the user.
MAX_PAGE_AREA_RATIO = 0.95


def order_corners(pts: np.ndarray) -> np.ndarray:
    """Order 4 points as top-left, top-right, bottom-right, bottom-left.

    Sums and differences of the coordinates separate the corners regardless of
    the order findContours happened to return them in.
    """
    pts = pts.reshape(4, 2).astype("float32")
    ordered = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    ordered[0] = pts[np.argmin(s)]  # top-left has the smallest x+y
    ordered[2] = pts[np.argmax(s)]  # bottom-right the largest
    d = np.diff(pts, axis=1)
    ordered[1] = pts[np.argmin(d)]  # top-right has the smallest y-x
    ordered[3] = pts[np.argmax(d)]
    return ordered


def find_page_quad(gray: np.ndarray):
    """Return the sheet's 4 corners, or None when no convincing page is found."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    # Close gaps where the paper edge fades into a similar background.
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    frame_area = gray.shape[0] * gray.shape[1]

    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        area = cv2.contourArea(contour)
        if area < frame_area * MIN_PAGE_AREA_RATIO:
            break  # sorted by area, so everything after this is smaller too
        if area > frame_area * MAX_PAGE_AREA_RATIO:
            continue
        approx = cv2.approxPolyDP(contour, 0.02 * cv2.arcLength(contour, True), True)
        if len(approx) == 4 and cv2.isContourConvex(approx):
            return order_corners(approx)
    return None


def warp_to_rectangle(image: np.ndarray, quad: np.ndarray) -> np.ndarray:
    """Flatten the quadrilateral onto a head-on rectangle."""
    tl, tr, br, bl = quad
    width = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
    height = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
    width, height = max(width, 1), max(height, 1)

    destination = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype="float32",
    )
    matrix = cv2.getPerspectiveTransform(quad, destination)
    return cv2.warpPerspective(image, matrix, (width, height))


def binarize_strokes(
    gray: np.ndarray, adaptive: bool = True, denoise: bool = True, close: bool = True
) -> np.ndarray:
    """Reduce a photographed drawing to black strokes on white.

    Adaptive thresholding rather than a global one: a photo is usually brighter
    on the side the light comes from, and a single cutoff loses strokes there.
    """
    # Flatten the lighting gradient first so thresholding sees even paper.
    background = cv2.medianBlur(gray, 51)
    normalized = cv2.divide(gray, background, scale=255)

    if adaptive:
        binary = cv2.adaptiveThreshold(
            normalized, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 15
        )
    else:
        # Otsu: one global cutoff. Kept switchable for the ablation study.
        binary = cv2.threshold(
            normalized, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )[1]

    if denoise:
        binary = cv2.medianBlur(binary, 3)  # drop paper grain
    if close:
        # Rejoin strokes the threshold nibbled through.
        binary = cv2.morphologyEx(
            binary, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8), iterations=1
        )
    return binary


def enhance_to_binary(
    image_bytes: bytes, warp: bool = True, **binarize_options
) -> tuple[np.ndarray, bool]:
    """Photo bytes in, binary image array out. Returns (image, page_detected).

    The switches exist for the ablation study in eval/; production uses the
    defaults, which is every stage enabled.
    """
    buffer = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Image could not be decoded")

    scale = WORKING_EDGE / max(image.shape[:2])
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    quad = find_page_quad(gray) if warp else None
    if quad is not None:
        gray = cv2.cvtColor(warp_to_rectangle(image, quad), cv2.COLOR_BGR2GRAY)

    return binarize_strokes(gray, **binarize_options), quad is not None


def enhance_wireframe(image_bytes: bytes) -> tuple[bytes, bool]:
    """Photo bytes in, clean PNG bytes out. Returns (png, page_was_detected)."""
    cleaned, page_detected = enhance_to_binary(image_bytes)
    ok, encoded = cv2.imencode(".png", cleaned)
    if not ok:
        raise ValueError("Processed image could not be encoded")
    return encoded.tobytes(), page_detected
