import json
import unittest

from support import EXAMPLES_DIR, GOLDEN_DIR, assert_fits, assert_no_ansi, render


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

    def test_deterministic_and_ansi_free(self):
        data = json.loads((EXAMPLES_DIR / "tour.json").read_text(encoding="utf-8"))
        first = render(data, width=80)
        second = render(data, width=80)
        self.assertEqual(first, second)
        decorated = render(data, width=80, emoji=True)
        self.assertNotEqual(decorated, first)
        self.assertIn("🟢", decorated)
        self.assertNotIn("\x1b", decorated)

    def test_emoji_accents_and_fits(self):
        for name in ("tour.json", "charts.json", "table.json"):
            data = json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))
            for width in (40, 80, 120):
                for ascii_mode in (False, True):
                    with self.subTest(example=name, width=width, ascii=ascii_mode):
                        plain = render(data, width=width, ascii_mode=ascii_mode)
                        decorated = render(
                            data,
                            width=width,
                            ascii_mode=ascii_mode,
                            emoji=True,
                        )
                        assert_no_ansi(self, plain)
                        assert_no_ansi(self, decorated)
                        assert_fits(self, decorated, width)
                        if ascii_mode:
                            self.assertTrue(decorated.isascii())
                            self.assertEqual(decorated, plain)
                        elif name in ("tour.json", "charts.json"):
                            self.assertNotEqual(decorated, plain)
                        else:
                            self.assertEqual(decorated, plain)


if __name__ == "__main__":
    unittest.main()
