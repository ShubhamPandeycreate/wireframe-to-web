"""Tests for the classical detector and the HTML emitter.

Each test draws one piece of notation on a blank page and checks it is read
back as the element the notation stands for.
"""
import unittest

import cv2
import numpy as np

from app.services.detect import detect_elements, group_rows, scene_graph
from app.services.emit import render

SIZE = 1000


def blank():
    return np.full((SIZE, SIZE), 255, np.uint8)


def kinds(binary):
    """Every detected kind, flattened across the tree."""
    found = []

    def walk(nodes):
        for node in nodes:
            found.append(node.kind)
            walk(node.children)

    walk(detect_elements(binary))
    return found


class TestNotation(unittest.TestCase):
    def test_box_with_an_x_is_an_image(self):
        page = blank()
        cv2.rectangle(page, (300, 300), (700, 600), 0, 3)
        cv2.line(page, (300, 300), (700, 600), 0, 3)
        cv2.line(page, (700, 300), (300, 600), 0, 3)
        self.assertEqual(kinds(page), ["image"])

    def test_wide_bar_at_the_top_is_a_nav(self):
        page = blank()
        cv2.rectangle(page, (50, 40), (950, 120), 0, 3)
        self.assertEqual(kinds(page), ["nav"])

    def test_the_same_bar_lower_down_is_an_input(self):
        page = blank()
        cv2.rectangle(page, (50, 600), (950, 680), 0, 3)
        self.assertEqual(kinds(page), ["input"])

    def test_pen_weight_separates_heading_from_text(self):
        page = blank()
        cv2.line(page, (100, 300), (700, 300), 0, 14)   # heavy
        cv2.line(page, (100, 400), (700, 400), 0, 5)    # light
        self.assertEqual(sorted(kinds(page)), ["heading", "text"])

    def test_a_lone_line_is_text_because_weight_is_relative(self):
        # With nothing to compare against there is no "heavier than the rest".
        page = blank()
        cv2.line(page, (100, 300), (700, 300), 0, 14)
        self.assertEqual(kinds(page), ["text"])

    def test_small_circle_is_an_avatar(self):
        page = blank()
        cv2.circle(page, (500, 500), 30, 0, 3)
        self.assertEqual(kinds(page), ["avatar"])

    def test_small_box_is_a_button(self):
        page = blank()
        cv2.rectangle(page, (100, 500), (280, 570), 0, 3)
        self.assertEqual(kinds(page), ["button"])

    def test_box_holding_other_elements_is_a_card_with_children(self):
        page = blank()
        cv2.rectangle(page, (100, 300), (500, 700), 0, 3)
        cv2.circle(page, (160, 370), 28, 0, 3)
        cv2.line(page, (130, 480), (450, 480), 0, 5)
        roots = detect_elements(page)
        self.assertEqual(len(roots), 1)
        self.assertEqual(roots[0].kind, "card")
        self.assertEqual(sorted(c.kind for c in roots[0].children), ["avatar", "text"])

    def test_handwriting_inside_a_button_is_not_structure(self):
        page = blank()
        cv2.rectangle(page, (100, 500), (300, 580), 0, 3)
        cv2.putText(page, "Go", (150, 555), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 0, 3)
        self.assertEqual(kinds(page), ["button"])

    def test_blank_page_has_no_elements(self):
        self.assertEqual(detect_elements(blank()), [])


class TestLayout(unittest.TestCase):
    def test_side_by_side_boxes_form_one_row(self):
        page = blank()
        for x in (60, 370, 680):
            cv2.rectangle(page, (x, 400), (x + 260, 700), 0, 3)
        rows = group_rows(detect_elements(page))
        self.assertEqual([len(row) for row in rows], [3])
        self.assertEqual([e.x for e in rows[0]], sorted(e.x for e in rows[0]))

    def test_stacked_boxes_form_separate_rows(self):
        page = blank()
        cv2.rectangle(page, (60, 200), (400, 420), 0, 3)
        cv2.rectangle(page, (60, 520), (400, 740), 0, 3)
        self.assertEqual(len(group_rows(detect_elements(page))), 2)


class TestEmit(unittest.TestCase):
    def test_a_row_of_cards_becomes_a_responsive_grid(self):
        page = blank()
        for x in (60, 370, 680):
            cv2.rectangle(page, (x, 400), (x + 260, 700), 0, 3)
        html = render(page)
        self.assertIn("md:grid-cols-3", html)
        self.assertEqual(html.count("rounded-2xl border"), 3)

    def test_output_is_a_bare_component_and_deterministic(self):
        page = blank()
        cv2.rectangle(page, (50, 40), (950, 120), 0, 3)
        cv2.line(page, (100, 300), (700, 300), 0, 14)   # heavy: the heading
        cv2.line(page, (100, 380), (700, 380), 0, 5)    # body lines to compare with
        cv2.line(page, (100, 430), (600, 430), 0, 5)
        html = render(page)
        self.assertIn("<nav", html)
        self.assertIn("<h2", html)
        self.assertNotIn("<html", html)
        self.assertEqual(html, render(page))

    def test_a_sketch_with_no_image_box_still_gets_a_picture(self):
        page = blank()
        cv2.rectangle(page, (50, 40), (950, 120), 0, 3)      # nav only
        cv2.line(page, (100, 300), (700, 300), 0, 5)
        html = render(page)
        self.assertEqual(html.count("<img"), 1)
        self.assertIn("https://picsum.photos/seed/", html)

    def test_a_drawn_image_box_is_used_instead_of_adding_a_banner(self):
        page = blank()
        cv2.rectangle(page, (300, 300), (700, 600), 0, 3)
        cv2.line(page, (300, 300), (700, 600), 0, 3)
        cv2.line(page, (700, 300), (300, 600), 0, 3)
        html = render(page)
        self.assertEqual(html.count("<img"), 1)
        self.assertNotIn("Banner photo", html)

    def test_avatars_alone_do_not_count_as_the_pages_picture(self):
        page = blank()
        cv2.circle(page, (500, 500), 30, 0, 3)
        html = render(page)
        self.assertIn("Banner photo", html)

    def test_page_ends_with_a_footer_and_cards_with_a_link(self):
        page = blank()
        for x in (60, 370, 680):
            cv2.rectangle(page, (x, 400), (x + 260, 700), 0, 3)
        html = render(page)
        self.assertEqual(html.count("<footer"), 1)
        self.assertEqual(html.count("&rarr;</a>"), 3)

    def test_scene_graph_reports_counts_and_size(self):
        page = blank()
        cv2.circle(page, (500, 500), 30, 0, 3)
        graph = scene_graph(page)
        self.assertEqual(graph["counts"], {"avatar": 1})
        self.assertEqual((graph["width"], graph["height"]), (SIZE, SIZE))



class TestRealSketchThroughProductionPath(unittest.TestCase):
    """The hand-drawn sample, read the way the engine reads it.

    An earlier check thresholded this file directly and passed, while the
    engine's own binarisation was fragmenting its thin lines and turning nine
    of them into headings. This goes through the production path on purpose.
    """

    def setUp(self):
        from pathlib import Path

        from app.services.preprocess import enhance_to_binary

        sample = Path(__file__).resolve().parents[2] / "test-wireframe.png"
        binary, _ = enhance_to_binary(sample.read_bytes())
        self.counts = scene_graph(binary)["counts"]

    def test_reads_the_layout_that_was_drawn(self):
        self.assertEqual(self.counts.get("nav"), 1)
        self.assertEqual(self.counts.get("image"), 1)
        self.assertEqual(self.counts.get("card"), 3)
        self.assertEqual(self.counts.get("avatar"), 3)

    def test_only_the_two_heavy_lines_are_headings(self):
        self.assertEqual(self.counts.get("heading"), 2)
        self.assertEqual(self.counts.get("text"), 15)


if __name__ == "__main__":
    unittest.main()
