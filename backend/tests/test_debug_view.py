"""Tests for the stage-by-stage pipeline view."""
import unittest

import cv2
import numpy as np

SIZE = 1000


def blank():
    return np.full((SIZE, SIZE), 255, np.uint8)


class TestPipelineStages(unittest.TestCase):
    def test_a_canvas_drawing_reports_no_page_and_still_detects(self):
        from app.services.debug_view import pipeline_stages

        page = blank()
        cv2.rectangle(page, (50, 40), (950, 120), 0, 3)
        ok, encoded = cv2.imencode(".png", page)
        self.assertTrue(ok)
        result = pipeline_stages(encoded.tobytes())

        names = [stage["name"] for stage in result["stages"]]
        self.assertEqual(names, ["Input", "Edges", "No page found", "Binarised", "Detected"])
        self.assertFalse(result["page_detected"])
        self.assertEqual(result["counts"], {"nav": 1})
        self.assertEqual(list(result["legend"]), ["nav"])
        # every stage that has a picture carries a decodable data URL
        for stage in result["stages"]:
            if stage["image"] is not None:
                self.assertTrue(stage["image"].startswith("data:image/"))


if __name__ == "__main__":
    unittest.main()
