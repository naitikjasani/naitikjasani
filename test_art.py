import re
import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import art

WEEKS = [(date(2026, 11, 2) + timedelta(weeks=i), n) for i, n in enumerate([3, 0, 12, 5, 9])]


def drawings():
    for theme in art.THEMES:
        yield f"header-{theme}", art.header(theme)
        for slug in art.PROJECTS:
            yield f"{slug}-{theme}", art.banner(slug, theme)
        yield f"activity-{theme}", art.activity(WEEKS, theme, "the week of 2 Nov 2026")
        yield f"stack-{theme}", art.stack(theme)


class ArtTest(unittest.TestCase):
    def test_every_drawing_is_valid_svg_with_a_title(self):
        for name, svg in drawings():
            with self.subTest(name):
                root = ET.fromstring(svg)
                self.assertTrue(root.tag.endswith("svg"))
                self.assertTrue(root.find("{http://www.w3.org/2000/svg}title").text.strip())

    def test_nothing_is_loaded_from_outside(self):
        for name, svg in drawings():
            with self.subTest(name):
                self.assertEqual(re.findall(r"(?:href|src|url)\((?!data:)[^)]*\)|href=\"http", svg), [])

    def test_header_animation_respects_reduced_motion(self):
        self.assertIn("@media (prefers-reduced-motion:reduce){.dr,.in{animation:none}}", art.header("dark"))

    def test_themes_use_their_own_inks(self):
        self.assertIn(art.THEMES["dark"]["accent"], art.banner("eks", "dark"))
        self.assertIn(art.THEMES["light"]["accent"], art.banner("eks", "light"))
        self.assertNotIn(art.THEMES["dark"]["accent"], art.banner("eks", "light"))

    def test_activity_labels_total_peak_and_current_week(self):
        svg = art.activity(WEEKS, "dark", "the week of 2 Nov 2026")
        self.assertIn("29 commits", svg)
        self.assertIn(">12</text>", svg)  # the peak
        self.assertIn(">9</text>", svg)  # this week
        self.assertEqual(svg.count("<path d="), 4)  # a bar per non-empty week

    def test_activity_handles_a_quiet_window(self):
        svg = art.activity([(date(2026, 12, 21), 0)], "light", "the week of 21 Dec 2026")
        ET.fromstring(svg)
        self.assertIn("0 commits", svg)

    def test_every_stack_tool_has_an_icon_or_a_word_mark(self):
        for _, items in art.STACK:
            for slug, label in items:
                with self.subTest(label):
                    self.assertTrue(slug is None or slug in art.ICONS)
                    self.assertLessEqual(len(items), 8)

    def test_logos_stay_legible_on_both_themes(self):
        for theme, t in art.THEMES.items():
            for _, items in art.STACK:
                for slug, label in items:
                    if slug:
                        with self.subTest(theme=theme, tool=label):
                            self.assertGreaterEqual(art.contrast(art.brand_ink(art.ICONS[slug]["hex"], theme), t["bg"]), 3.0)

    def test_monochrome_brands_take_the_theme_ink(self):
        self.assertEqual(art.brand_ink("000000", "dark"), art.THEMES["dark"]["fg"])
        self.assertEqual(art.brand_ink("0A0A0A", "light"), art.THEMES["light"]["fg"])

    def test_readable_keeps_colours_that_already_pass(self):
        self.assertEqual(art.readable("3178C6", "#FFFFFF"), "#3178C6")


if __name__ == "__main__":
    unittest.main()
