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



def _pinhole_corners(true_ratio, pitch_deg, yaw_deg, width=1500, height=1200, focal=1400):
    """Corners (tl, tr, br, bl) of a sheet as a pinhole camera would see it."""
    pitch, yaw = np.radians(pitch_deg), np.radians(yaw_deg)
    rx = np.array([[1, 0, 0], [0, np.cos(pitch), -np.sin(pitch)], [0, np.sin(pitch), np.cos(pitch)]])
    ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    w, h = true_ratio, 1.0
    sheet = np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]])
    points = sheet @ (ry @ rx).T
    points[:, 2] += 1.9 * max(w, h) * focal / min(width, height)
    u = focal * points[:, 0] / points[:, 2] + width / 2
    v = focal * points[:, 1] / points[:, 2] + height / 2
    return np.float32(np.stack([u, v], axis=1)), (height, width)


class TestAspectRatio(unittest.TestCase):
    def test_recovers_a4_from_a_tilted_view_where_side_lengths_do_not(self):
        from app.services.preprocess import estimate_aspect_ratio, side_length_ratio

        quad, shape = _pinhole_corners(1.414, pitch_deg=30, yaw_deg=20)
        self.assertAlmostEqual(estimate_aspect_ratio(quad, shape), 1.414, delta=0.01)
        # the naive measure is what the pipeline used before, and it is well off
        self.assertGreater(abs(side_length_ratio(quad) - 1.414), 0.08)

    def test_recovers_portrait_and_square_sheets(self):
        from app.services.preprocess import estimate_aspect_ratio

        for true_ratio in (0.707, 1.0):
            quad, shape = _pinhole_corners(true_ratio, pitch_deg=-25, yaw_deg=12)
            self.assertAlmostEqual(
                estimate_aspect_ratio(quad, shape), true_ratio, delta=0.01
            )

    def test_head_on_view_falls_back_to_side_lengths(self):
        # With no perspective the focal length cannot be solved for; the side
        # lengths are exact here, so falling back to them is the right answer.
        from app.services.preprocess import estimate_aspect_ratio

        quad, shape = _pinhole_corners(1.414, pitch_deg=0, yaw_deg=0)
        self.assertAlmostEqual(estimate_aspect_ratio(quad, shape), 1.414, delta=0.01)

    def test_flattened_page_has_the_recovered_proportions(self):
        from app.services.preprocess import warp_to_rectangle

        quad, shape = _pinhole_corners(1.414, pitch_deg=28, yaw_deg=-18)
        flat = warp_to_rectangle(np.zeros((*shape, 3), np.uint8), quad)
        self.assertAlmostEqual(flat.shape[1] / flat.shape[0], 1.414, delta=0.02)


class TestRobustness(unittest.TestCase):
    def test_a_large_box_on_a_white_canvas_is_not_mistaken_for_the_sheet(self):
        # A login form's own outline covers enough of the frame to pass as paper.
        canvas = np.full((1024, 1024), 255, np.uint8)
        cv2.rectangle(canvas, (280, 180), (740, 840), 0, 4)
        self.assertIsNone(find_page_quad(canvas))

    def test_white_on_black_is_read_as_ink_on_paper(self):
        board = np.zeros((600, 600), np.uint8)
        cv2.rectangle(board, (100, 100), (500, 300), 255, 4)
        binary = binarize_strokes(board)
        self.assertGreater((binary == 255).mean(), 0.9)       # mostly paper
        self.assertEqual(int(binary[100, 300]), 0)            # the stroke is ink

    def test_faint_notebook_rules_are_dropped_and_ink_is_kept(self):
        paper = np.full((600, 600), 252, np.uint8)
        for y in range(40, 600, 44):
            cv2.line(paper, (0, y), (599, y), 203, 1)
        cv2.rectangle(paper, (100, 100), (500, 300), 25, 4)
        binary = binarize_strokes(paper)
        self.assertEqual(int((binary[40, 5:95] == 0).sum()), 0)   # a rule, clear of ink
        self.assertEqual(int(binary[100, 300]), 0)                # the box edge

    def test_a_tiny_image_is_enlarged_before_processing(self):
        from app.services.preprocess import load_working_image

        small = np.full((200, 200, 3), 255, np.uint8)
        ok, encoded = cv2.imencode(".png", small)
        self.assertGreaterEqual(max(load_working_image(encoded.tobytes()).shape[:2]), 1000)

    def test_a_transparent_background_becomes_white_paper(self):
        from app.services.preprocess import load_working_image

        rgba = np.zeros((300, 300, 4), np.uint8)            # fully transparent, black beneath
        cv2.line(rgba, (50, 150), (250, 150), (0, 0, 0, 255), 5)
        ok, encoded = cv2.imencode(".png", rgba)
        image = load_working_image(encoded.tobytes())
        self.assertEqual(image.shape[2], 3)
        self.assertGreater(int(image[10, 10].min()), 250)   # background is paper


if __name__ == "__main__":
    unittest.main()
