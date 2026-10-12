"""Tests for the photo-to-flat-sketch pipeline.

The end-to-end test synthesises what the pipeline exists for: a sheet of paper
photographed at an angle under uneven light, on a desk.
"""
import unittest

import cv2
import numpy as np

from app.services.preprocess import (
    binarize_strokes,
    enhance_wireframe,
    find_page_quad,
    order_corners,
)


def _photo_of_a_sheet(skewed=True, lit_unevenly=True):
    """Render a drawing on paper, on a desk, optionally shot at an angle."""
    sheet = np.full((600, 800, 3), 250, np.uint8)
    cv2.rectangle(sheet, (60, 50), (740, 130), (20, 20, 20), 3)       # nav bar
    cv2.rectangle(sheet, (60, 200), (380, 430), (20, 20, 20), 3)      # a card
    cv2.line(sheet, (420, 230), (730, 230), (20, 20, 20), 3)          # text line

    canvas = np.full((900, 1200, 3), 130, np.uint8)                   # desk
    src = np.float32([[0, 0], [800, 0], [800, 600], [0, 600]])
    dst = (
        np.float32([[180, 90], [1010, 170], [960, 790], [140, 700]])
        if skewed
        else np.float32([[200, 150], [1000, 150], [1000, 750], [200, 750]])
    )
    photo = cv2.warpPerspective(
        sheet, cv2.getPerspectiveTransform(src, dst), (1200, 900),
        borderMode=cv2.BORDER_TRANSPARENT, dst=canvas,
    )
    if lit_unevenly:
        yy, xx = np.mgrid[0:900, 0:1200].astype(np.float32)
        gradient = 1.3 - 0.5 * (xx / 1200) - 0.2 * (yy / 900)
        photo = np.clip(photo.astype(np.float32) * gradient[..., None], 0, 255).astype(np.uint8)
    return photo


class TestOrderCorners(unittest.TestCase):
    def test_orders_any_rotation_to_tl_tr_br_bl(self):
        corners = np.array([[10, 10], [100, 12], [98, 80], [8, 78]], dtype="float32")
        for roll in range(4):
            ordered = order_corners(np.roll(corners, roll, axis=0))
            np.testing.assert_allclose(ordered, corners, atol=1)


class TestPageDetection(unittest.TestCase):
    def test_finds_the_sheet_in_an_angled_photo(self):
        gray = cv2.cvtColor(_photo_of_a_sheet(), cv2.COLOR_BGR2GRAY)
        quad = find_page_quad(gray)
        self.assertIsNotNone(quad, "the sheet should have been found")
        self.assertEqual(quad.shape, (4, 2))
        # corners should land near the ones the photo was built with
        for expected in ([180, 90], [1010, 170], [960, 790], [140, 700]):
            closest = min(np.linalg.norm(quad - np.array(expected), axis=1))
            self.assertLess(closest, 40, f"no corner near {expected}")

    def test_returns_none_when_there_is_no_page(self):
        # Edge detection on texture finds the frame border itself; that is not
        # a page, and claiming otherwise would mislead the user.
        noise = np.random.default_rng(0).integers(0, 255, (400, 400), dtype=np.uint8)
        self.assertIsNone(find_page_quad(noise))


class TestBinarize(unittest.TestCase):
    def test_produces_black_strokes_on_white_despite_a_lighting_gradient(self):
        gray = cv2.cvtColor(_photo_of_a_sheet(skewed=False), cv2.COLOR_BGR2GRAY)
        binary = binarize_strokes(gray)
        self.assertEqual(sorted(np.unique(binary)), [0, 255])
        # ink is a minority of the page: strokes survived without flooding
        self.assertLess((binary < 128).mean(), 0.5)
        self.assertGreater((binary < 128).mean(), 0.01)


class TestEnhanceWireframe(unittest.TestCase):
    def test_flattens_and_cleans_a_photographed_sheet(self):
        ok, encoded = cv2.imencode(".png", _photo_of_a_sheet())
        self.assertTrue(ok)
        out, page_detected = enhance_wireframe(encoded.tobytes())
        self.assertTrue(page_detected)

        image = cv2.imdecode(np.frombuffer(out, np.uint8), cv2.IMREAD_GRAYSCALE)
        self.assertEqual(sorted(np.unique(image)), [0, 255])
        # the desk is gone: the result is the page, so it is smaller than the frame
        self.assertLess(image.shape[1], 1200)

    def test_still_cleans_an_image_with_no_page_to_find(self):
        # e.g. an on-screen drawing, already cropped to the sketch
        drawing = np.full((400, 400), 255, np.uint8)
        cv2.rectangle(drawing, (50, 50), (350, 150), 0, 3)
        ok, encoded = cv2.imencode(".png", drawing)
        self.assertTrue(ok)
        out, page_detected = enhance_wireframe(encoded.tobytes())
        self.assertFalse(page_detected)
        self.assertGreater(len(out), 0)

    def test_rejects_bytes_that_are_not_an_image(self):
        with self.assertRaises(ValueError):
            enhance_wireframe(b"this is not an image")


if __name__ == "__main__":
    unittest.main()
