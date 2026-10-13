"""Turn a photo of a paper wireframe into a clean, flat sketch.

A phone photo arrives skewed, unevenly lit and full of desk around the edges.
The vision models cope far better with a flat, high-contrast drawing, so this
does what a document scanner does: find the sheet, warp it to a rectangle, then
threshold it to black strokes on white.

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

# Mean grey levels a sheet must differ from its surroundings by, out of 255.
PAGE_CONTRAST = 25

# How far from paper towards the darkest strokes a pixel must be to count as
# ink, as a fraction of that range.
INK_CONTRAST = 0.30

# Inputs smaller than this are enlarged first: at 200px a pen stroke is under a
# pixel wide and outlines break apart.
MIN_WORKING_EDGE = 1000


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


def page_edges(gray: np.ndarray) -> np.ndarray:
    """The edge map the page finder searches."""
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    # Close gaps where the paper edge fades into a similar background.
    return cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)


def find_page_quad(gray: np.ndarray):
    """Return the sheet's 4 corners, or None when no convincing page is found."""
    edges = page_edges(gray)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    frame_area = gray.shape[0] * gray.shape[1]

    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        area = cv2.contourArea(contour)
        if area < frame_area * MIN_PAGE_AREA_RATIO:
            break  # sorted by area, so everything after this is smaller too
        if area > frame_area * MAX_PAGE_AREA_RATIO:
            continue
        approx = cv2.approxPolyDP(contour, 0.02 * cv2.arcLength(contour, True), True)
        if len(approx) == 4 and cv2.isContourConvex(approx) and _stands_out(gray, approx):
            return order_corners(approx)
    return None


def _stands_out(gray: np.ndarray, quad: np.ndarray) -> bool:
    """True when the region is a different brightness from its surroundings.

    Paper on a desk is; a large box drawn on a white canvas is not. Without
    this a login form's own outline was taken for the sheet and "flattened",
    which threw the form's border away and stretched what was inside it.
    """
    inside = np.zeros(gray.shape, np.uint8)
    cv2.fillConvexPoly(inside, quad.reshape(-1, 2).astype(np.int32), 255)
    outside = cv2.bitwise_not(inside)
    if not outside.any():
        return False
    difference = abs(float(cv2.mean(gray, inside)[0]) - float(cv2.mean(gray, outside)[0]))
    return difference >= PAGE_CONTRAST


# A focal length outside this range, as a multiple of the image's long edge, is
# not a camera anyone photographs paper with: it means the solve was
# ill-conditioned rather than that the lens is extraordinary.
PLAUSIBLE_FOCAL = (0.5, 4.0)


def side_length_ratio(quad: np.ndarray) -> float:
    tl, tr, br, bl = quad
    width = max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl))
    height = max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl))
    return float(width / max(height, 1e-6))


def estimate_aspect_ratio(quad: np.ndarray, image_shape) -> float:
    """True width / height of the sheet, undoing perspective foreshortening.

    Measuring the quadrilateral's sides is not enough: the far edge of a tilted
    sheet looks shorter, so the ratio of side lengths is off by 11% on average
    and 30% at worst for ordinary phone angles. The four corners do determine
    the answer under a pinhole camera with square pixels and its principal
    point at the image centre (Zhang and He, "Whiteboard Scanning and Image
    Enhancement", 2007): the two pairs of opposite edges give two vanishing
    directions, those must be perpendicular in space, and that fixes the focal
    length and with it the ratio.

    Head-on, the vanishing points run off to infinity and the focal length is
    unconstrained, so an implausible one is taken as the sign of a bad solve
    and the side lengths are used instead. They are accurate in exactly that
    case.
    """
    height, width = image_shape[:2]
    centre = np.array([width / 2.0, height / 2.0])
    tl, tr, br, bl = (np.append(np.asarray(p, dtype=float) - centre, 1.0) for p in quad)
    m1, m2, m3, m4 = tl, tr, bl, br

    with np.errstate(divide="ignore", invalid="ignore"):
        k2 = np.dot(np.cross(m1, m4), m3) / np.dot(np.cross(m2, m4), m3)
        k3 = np.dot(np.cross(m1, m4), m2) / np.dot(np.cross(m3, m4), m2)
        n2 = k2 * m2 - m1
        n3 = k3 * m3 - m1
        focal_squared = -(n2[0] * n3[0] + n2[1] * n3[1]) / (n2[2] * n3[2])

    fallback = side_length_ratio(quad)
    if not np.isfinite(focal_squared) or focal_squared <= 0:
        return fallback
    focal = np.sqrt(focal_squared)
    low, high = (bound * max(width, height) for bound in PLAUSIBLE_FOCAL)
    if not low <= focal <= high:
        return fallback

    ratio_squared = (
        ((n2[0] ** 2 + n2[1] ** 2) / focal_squared + n2[2] ** 2)
        / ((n3[0] ** 2 + n3[1] ** 2) / focal_squared + n3[2] ** 2)
    )
    if not np.isfinite(ratio_squared) or ratio_squared <= 0:
        return fallback
    return float(np.sqrt(ratio_squared))


def page_transform(quad: np.ndarray, image_shape):
    """Homography taking the sheet to a rectangle of its true proportions.

    Returns (matrix, (width, height)). The output keeps the pixel area the
    side lengths suggest, so correcting the proportions costs no resolution.
    """
    tl, tr, br, bl = quad
    area = (
        max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl))
        * max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl))
    )
    ratio = estimate_aspect_ratio(quad, image_shape)
    width = max(int(round(np.sqrt(area * ratio))), 1)
    height = max(int(round(np.sqrt(area / ratio))), 1)

    destination = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype="float32",
    )
    return cv2.getPerspectiveTransform(quad, destination), (width, height)


def warp_to_rectangle(image: np.ndarray, quad: np.ndarray) -> np.ndarray:
    """Flatten the quadrilateral onto a head-on rectangle."""
    matrix, size = page_transform(quad, image.shape)
    return cv2.warpPerspective(image, matrix, size)


def binarize_strokes(
    gray: np.ndarray, adaptive: bool = True, denoise: bool = False, close: bool = False
) -> np.ndarray:
    """Reduce a photographed drawing to black strokes on white.

    Adaptive thresholding rather than a global one: a photo is usually brighter
    on the side the light comes from, and a single cutoff loses strokes there.

    `denoise` and `close` are off by default because measurement said so. On
    the dev split a 3x3 median filter fragments thin pen lines, and closing the
    ink costs about ten points of F1 on photographs. Specks are dropped later
    by the detector's own size floor, so nothing is lost by skipping them here.
    Both stay available so the evaluation can keep showing what they cost.
    """
    # Chalk on a blackboard, or a dark-mode screenshot: make it ink on paper.
    if np.median(gray) < 128:
        gray = cv2.bitwise_not(gray)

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

    # Keep a mark only where it sits against clearly dark ink. A local threshold
    # alone also fires on anything slightly darker than its neighbourhood, which
    # turned the printed rules of notebook paper into a hundred lines of "text".
    # Cutting every faint pixel instead thins blurred strokes unevenly, so the
    # test is applied to a stroke's core and its fringe is kept with it.
    # Relative to the darkest ink, so faint pencil still counts.
    darkest = float(np.percentile(normalized, 1))
    core = (normalized < 255 - INK_CONTRAST * (255 - darkest)).astype(np.uint8)
    near_core = cv2.dilate(core, np.ones((5, 5), np.uint8))
    binary[near_core == 0] = 255

    if denoise:
        binary = cv2.medianBlur(binary, 3)  # drop paper grain
    if close:
        # Closing the ink means OPEN here: strokes are black on white, and
        # morphology acts on the white. MORPH_CLOSE on this polarity erases
        # thin strokes instead of rejoining them.
        binary = cv2.morphologyEx(
            binary, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8), iterations=1
        )
    return binary


def load_working_image(image_bytes: bytes) -> np.ndarray:
    """Decode an upload and bring it to the working resolution."""
    image = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError("Image could not be decoded")
    if image.dtype != np.uint8:
        image = cv2.convertScaleAbs(image, alpha=255.0 / np.iinfo(image.dtype).max)
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif image.shape[2] == 4:
        # A transparent background has no colour of its own; put it on paper.
        alpha = image[..., 3:4].astype(np.float32) / 255
        image = (image[..., :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)

    longest = max(image.shape[:2])
    if longest > WORKING_EDGE:
        scale = WORKING_EDGE / longest
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    elif longest < MIN_WORKING_EDGE:
        scale = MIN_WORKING_EDGE / longest
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return image


def enhance_to_binary(
    image_bytes: bytes, warp: bool = True, **binarize_options
) -> tuple[np.ndarray, bool]:
    """Photo bytes in, binary image array out. Returns (image, page_detected).

    The switches exist for the ablation study in eval/; production uses the
    defaults.
    """
    image = load_working_image(image_bytes)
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
