import json
import unittest

from support import EXAMPLES_DIR, GOLDEN_DIR, assert_fits, assert_no_ansi, render, strip_ansi


class GoldenTests(unittest.TestCase):
    def test_table_golden(self):
        data = json.loads((EXAMPLES_DIR / "table.json").read_text(encoding="utf-8"))
        text = render(data, width=60)
        expected = (GOLDEN_DIR / "table_60.txt").read_text(encoding="utf-8")
        self.assertEqual(text, expected)

    def test_tour_golden(self):
        data = json.loads((EXAMPLES_DIR / "tour.json").read_text(encoding="utf-8"))
        text = render(data, width=80)
        expected = (GOLDEN_DIR / "tour_80.txt").read_text(encoding="utf-8")
        self.assertEqual(text, expected)

    def test_examples_fit_widths(self):
        for name in ("tour.json", "charts.json", "table.json"):
            data = json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))
            for width in (40, 80, 120):
                for ascii_mode in (False, True):
                    with self.subTest(example=name, width=width, ascii=ascii_mode):
                        text = render(data, width=width, ascii_mode=ascii_mode)
                        assert_fits(self, text, width)
                        assert_no_ansi(self, text)

    def test_deterministic_and_color_safe(self):
        data = json.loads((EXAMPLES_DIR / "tour.json").read_text(encoding="utf-8"))
        first = render(data, width=80)
        second = render(data, width=80)
        self.assertEqual(first, second)
        colored = render(data, width=80, color=True)
        self.assertNotEqual(colored, first)
        self.assertIn("\x1b[", colored)

    def test_color_strips_to_plain_and_fits(self):
        for name in ("tour.json", "charts.json", "table.json"):
            data = json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))
            for width in (40, 80, 120):
                for ascii_mode in (False, True):
                    with self.subTest(example=name, width=width, ascii=ascii_mode):
                        plain = render(data, width=width, ascii_mode=ascii_mode)
                        colored = render(
                            data,
                            width=width,
                            ascii_mode=ascii_mode,
                            color=True,
                        )
                        self.assertEqual(strip_ansi(colored), plain)
                        assert_fits(self, colored, width)


if __name__ == "__main__":
    unittest.main()
