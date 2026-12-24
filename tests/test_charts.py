import unittest

from support import assert_fits, assert_no_ansi, render
from gentui_lib.charts import render_chart


BRAILLE = set(chr(code) for code in range(0x2800, 0x2900))


class ChartTests(unittest.TestCase):
    def test_line_uses_braille(self):
        block = {"type": "chart", "kind": "line", "labels": ["a", "b", "c"], "values": [1, 3, 2]}
        text = "\n".join(render_chart(block, 60))
        self.assertTrue(any(ch in BRAILLE for ch in text))
        self.assertIn("│", text)

    def test_scatter_uses_braille(self):
        block = {"type": "chart", "kind": "scatter", "values": [1, 5, 3]}
        text = "\n".join(render_chart(block, 60))
        self.assertTrue(any(ch in BRAILLE for ch in text))

    def test_ascii_line(self):
        block = {"type": "chart", "kind": "line", "values": [1, 5, 3]}
        text = "\n".join(render_chart(block, 60, ascii_mode=True))
        self.assertIn("#", text)
        self.assertFalse(any(ch in BRAILLE for ch in text))
        self.assertIn("+", text)

    def test_bar(self):
        block = {"type": "chart", "kind": "bar", "labels": ["A", "B"], "values": [10, 20]}
        text = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("█", text)
        self.assertIn("10", text)
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        self.assertIn("🟩", emoji_text)
        self.assertIn("20", text)
        ascii_text = "\n".join(render_chart(block, 60, ascii_mode=True))
        self.assertNotIn("█", ascii_text)
        self.assertIn("#", ascii_text)

    def test_bar_multiple_series(self):
        block = {
            "type": "chart",
            "kind": "bar",
            "labels": ["A"],
            "series": [{"name": "2025", "values": [3]}, {"name": "2026", "values": [4]}],
        }
        text = "\n".join(render_chart(block, 60))
        self.assertIn("A · 2025", text)
        self.assertIn("A · 2026", text)

    def test_sparkline(self):
        block = {
            "type": "chart",
            "kind": "sparkline",
            "series": [{"name": "signups", "values": [1, 3, 2, 8]}],
        }
        text = "\n".join(render_chart(block, 60))
        self.assertIn("signups:", text)
        self.assertTrue(any(ch in "▁▂▃▄▅▆▇█" for ch in text))
        ascii_text = "\n".join(render_chart(block, 60, ascii_mode=True))
        self.assertNotIn("▁", ascii_text)

    def test_histogram(self):
        block = {"type": "chart", "kind": "histogram", "values": [1, 2, 2, 3, 5, 8, 9], "bins": 4}
        text = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("–", text)
        self.assertIn("█", text)

    def test_range(self):
        block = {"type": "chart", "kind": "range", "labels": ["Q1", "Q2"], "values": [[10, 20], [15, 30]]}
        text = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("├", text)
        self.assertIn("┤", text)
        self.assertIn("Q1", text)
        ascii_text = "\n".join(render_chart(block, 60, ascii_mode=True))
        self.assertIn("[", ascii_text)
        self.assertIn("]", ascii_text)

    def test_waterfall(self):
        block = {
            "type": "chart",
            "kind": "waterfall",
            "items": [{"label": "Revenue", "value": 120}, {"label": "Costs", "value": -45}],
        }
        text = "\n".join(render_chart(block, 60))
        self.assertIn("+120", text)
        self.assertIn("-45", text)
        self.assertIn("Total", text)
        self.assertIn("75", text)

    def test_waterfall_from_values(self):
        block = {
            "type": "chart",
            "kind": "waterfall",
            "labels": ["A", "B"],
            "values": [10, -3],
        }
        text = "\n".join(render_chart(block, 60))
        self.assertIn("Total", text)
        self.assertIn("7", text)

    def test_legend(self):
        block = {
            "type": "chart",
            "kind": "line",
            "series": [{"name": "2025", "values": [1, 2]}, {"name": "2026", "values": [2, 3]}],
        }
        text = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("● 2025", text)
        self.assertIn("● 2026", text)
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        self.assertIn("🟦 2025", emoji_text)
        self.assertIn("🟨 2026", emoji_text)

    def test_constant_values(self):
        for kind in ("line", "scatter", "bar", "sparkline", "range", "histogram"):
            if kind == "range":
                values = [[1, 1], [1, 1]]
            else:
                values = [1, 1, 1]
            block = {"type": "chart", "kind": kind, "values": values}
            text = "\n".join(render_chart(block, 60))
            self.assertTrue(text.strip(), kind)

    def test_single_point(self):
        text = "\n".join(render_chart({"type": "chart", "kind": "line", "values": [5]}, 60))
        self.assertTrue(any(ch in BRAILLE for ch in text))

    def test_widths_and_ascii(self):
        charts = [
            {"type": "chart", "kind": "line", "labels": ["Jan", "Feb", "Mar"], "values": [1, 5, 3], "height": 4},
            {"type": "chart", "kind": "scatter", "values": [1, 3, 2], "height": 3},
            {"type": "chart", "kind": "bar", "labels": ["North", "South"], "values": [-3, 5]},
            {"type": "chart", "kind": "sparkline", "values": [1, 2, 3, 4, 5]},
            {"type": "chart", "kind": "histogram", "values": list(range(20))},
            {"type": "chart", "kind": "range", "labels": ["A", "B"], "values": [[1, 2], [0, 10]]},
            {"type": "chart", "kind": "waterfall", "items": [{"label": "A", "value": 5}, {"label": "B", "value": -2}]},
        ]
        for width in (20, 40, 80, 120):
            for ascii_mode in (False, True):
                for chart in charts:
                    text = render(chart, width, ascii_mode=ascii_mode)
                    assert_fits(self, text, width)
                    assert_no_ansi(self, text)


if __name__ == "__main__":
    unittest.main()
