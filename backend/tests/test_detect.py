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
        self.assertIn("<h1", html)          # the first heading is the page title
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


class TestAwkwardInputs(unittest.TestCase):
    """Things people actually upload that are not a tidy sketch."""

    def test_a_line_drawn_into_a_box_is_split_from_it(self):
        # The SaaS preset does this: its title runs into the hero image.
        page = blank()
        cv2.rectangle(page, (560, 220), (940, 540), 0, 4)
        cv2.line(page, (560, 220), (940, 540), 0, 4)
        cv2.line(page, (940, 220), (560, 540), 0, 4)
        cv2.line(page, (100, 260), (600, 260), 0, 4)        # crosses the box edge
        cv2.line(page, (100, 320), (480, 320), 0, 4)        # for comparison
        self.assertEqual(sorted(kinds(page)), ["image", "text", "text"])

    def test_a_double_stroked_line_is_not_split_by_its_own_slivers(self):
        page = blank()
        cv2.line(page, (100, 300), (700, 300), 0, 3)
        cv2.line(page, (100, 304), (700, 305), 0, 3)        # second pass, slightly off
        self.assertEqual(kinds(page), ["text"])

    def test_vertical_strokes_are_ignored(self):
        page = blank()
        cv2.line(page, (500, 100), (500, 800), 0, 4)
        self.assertEqual(kinds(page), [])

    def test_a_photograph_is_refused_quickly_instead_of_hanging(self):
        import time

        from app.services.detect import NotASketch

        noise = np.random.default_rng(0).integers(0, 255, (800, 800), dtype=np.uint8)
        binary = cv2.threshold(noise, 127, 255, cv2.THRESH_BINARY)[1]
        started = time.time()
        with self.assertRaises(NotASketch):
            detect_elements(binary)
        self.assertLess(time.time() - started, 5)


class TestPageLayout(unittest.TestCase):
    def test_a_picture_beside_a_stack_of_lines_becomes_two_columns(self):
        page = blank()
        cv2.rectangle(page, (560, 200), (940, 520), 0, 4)
        cv2.line(page, (560, 200), (940, 520), 0, 4)
        cv2.line(page, (940, 200), (560, 520), 0, 4)
        for y in (240, 300, 360):
            cv2.line(page, (80, y), (480, y), 0, 4)
        html = render(page)
        self.assertIn("md:grid-cols-2", html)
        # the lines come first in the markup because they were drawn on the left
        self.assertLess(html.index("<h1"), html.index("<img"))

    def test_the_last_of_three_stacked_fields_is_the_submit_button(self):
        page = blank()
        cv2.rectangle(page, (280, 180), (740, 840), 0, 4)
        for y in (350, 450, 560):
            cv2.rectangle(page, (330, y), (694, y + 55), 0, 4)
        html = render(page)
        self.assertEqual(html.count("<input"), 2)
        self.assertIn("Sign in</button>", html)

    def test_lines_above_a_button_in_a_card_make_a_priced_plan(self):
        page = blank()
        for x in (60, 370, 680):
            cv2.rectangle(page, (x, 220), (x + 270, 900), 0, 4)
            for y in (280, 340, 420, 470, 520):
                cv2.line(page, (x + 30, y), (x + 200, y), 0, 4)
            cv2.rectangle(page, (x + 30, 780), (x + 240, 840), 0, 4)
        html = render(page)
        self.assertEqual(html.count("Choose plan"), 3)
        self.assertIn("/ month", html)
        self.assertEqual(html.count("<li"), 9)

    def test_a_title_drawn_in_the_middle_is_centred(self):
        page = blank()
        cv2.line(page, (350, 100), (650, 100), 0, 4)
        cv2.rectangle(page, (60, 300), (460, 700), 0, 4)
        cv2.rectangle(page, (540, 300), (940, 700), 0, 4)
        html = render(page)
        self.assertRegex(html, r"<h1 class=\"[^\"]*text-center")


if __name__ == "__main__":
    unittest.main()
