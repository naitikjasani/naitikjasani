import re
import unittest
import xml.etree.ElementTree as ET

import art

DATA = {
    "leetcode": {"solved": 614, "easy": 154, "medium": 406, "hard": 54, "rating": 1775, "top": 9.68},
    "codeforces": {"solved": 388, "max_rating": 1261},
    "github": {
        "commits": 79,
        "active_days": 21,
        "languages": [["JavaScript", 4], ["TypeScript", 3], ["Java", 3]],
        "days": {"2026-12-01": 1, "2026-12-09": 5, "2026-12-27": 0},
    },
}


def drawings():
    for theme in art.THEMES:
        yield f"header-{theme}", art.header(theme)
        for slug in art.PROJECTS:
            yield f"{slug}-{theme}", art.banner(slug, theme)
        yield f"story-{theme}", art.story(theme)
        yield f"stats-{theme}", art.stats(DATA, theme)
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

    def test_animation_respects_reduced_motion(self):
        self.assertIn("@media (prefers-reduced-motion:reduce){.dr,.in{animation:none}}", art.story("dark"))
        self.assertIn("@media (prefers-reduced-motion:reduce){.pulse{animation:none;opacity:0}}", art.header("dark"))

    def test_themes_use_their_own_inks(self):
        self.assertIn(art.THEMES["dark"]["accent"], art.banner("eks", "dark"))
        self.assertIn(art.THEMES["light"]["accent"], art.banner("eks", "light"))
        self.assertNotIn(art.THEMES["dark"]["accent"], art.banner("eks", "light"))

    def test_stats_show_the_headline_numbers(self):
        svg = art.stats(DATA, "dark")
        for figure in ("1,002", "1,775", "top 9.7% of contestants", ">79<", ">21<", "154 easy", "54 hard",
                       "Codeforces: 388 problems solved, peak rating 1,261", "4 repos"):
            self.assertIn(figure, svg)

    def test_stats_survive_missing_sources(self):
        svg = art.stats({"github": DATA["github"]}, "light")
        ET.fromstring(svg)
        self.assertIn("–", svg)  # an unknown figure is shown as a dash, never a made-up number

    def test_heat_levels_use_fixed_buckets(self):
        self.assertEqual([art.heat_level(n) for n in (0, 1, 2, 3, 4, 7, 8, 30)], [0, 1, 2, 2, 3, 3, 4, 4])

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
