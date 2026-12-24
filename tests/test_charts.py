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


class NewChartTests(unittest.TestCase):
    def test_bar_target_and_share(self):
        block = {
            "type": "chart",
            "kind": "bar",
            "labels": ["A", "B"],
            "values": [10, 30],
            "target": 20,
            "show_share": True,
        }
        plain = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("target 20", plain)
        self.assertIn("┊", plain)
        self.assertIn("(25%)", plain)
        self.assertIn("(75%)", plain)
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        self.assertIn("🟥", emoji_text)
        self.assertIn("🟩", emoji_text)

    def test_bar_items_tones(self):
        block = {
            "type": "chart",
            "kind": "bar",
            "items": [
                {"label": "A", "value": 1, "tone": "down"},
                {"label": "B", "value": 2, "tone": "up"},
            ],
        }
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        self.assertIn("🟥", emoji_text)
        self.assertIn("🟩", emoji_text)
        plain = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("A", plain)
        self.assertIn("B", plain)

    def test_stacked_bar(self):
        block = {
            "type": "chart",
            "kind": "bar",
            "labels": ["Q1", "Q2"],
            "series": [
                {"name": "Core", "values": [2, 3]},
                {"name": "Add-ons", "values": [1, 1]},
            ],
            "stacked": True,
        }
        plain = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("█ Core", plain)
        self.assertIn("▓ Add-ons", plain)
        self.assertIn("3", plain)
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        self.assertIn("🟦", emoji_text)
        self.assertIn("🟨", emoji_text)
        ascii_text = "\n".join(render_chart(block, 60, ascii_mode=True))
        self.assertIn("# Core", ascii_text)

    def test_line_target_and_annotations(self):
        block = {
            "type": "chart",
            "kind": "line",
            "labels": ["Jan", "Feb", "Mar"],
            "values": [1, 3, 2],
            "target": 2.5,
            "annotations": [
                {"label": "Peak", "x": "Feb", "y": 3},
                {"label": "Launch", "x": "Mar"},
            ],
        }
        plain = "\n".join(render_chart(block, 70, emoji=False))
        self.assertIn("target 2.5", plain)
        self.assertIn("◆ Peak (Feb)", plain)
        self.assertIn("┊ Launch (Mar)", plain)
        self.assertIn("┄", plain)
        ascii_text = "\n".join(render_chart(block, 70, ascii_mode=True))
        self.assertIn("- target 2.5", ascii_text)
        self.assertIn("* Peak (Feb)", ascii_text)
        self.assertIn(": Launch (Mar)", ascii_text)

    def test_line_end_labels_and_horizontal_legend(self):
        block = {
            "type": "chart",
            "kind": "line",
            "series": [
                {"name": "A", "values": [1, 2, 3]},
                {"name": "B", "values": [2, 3, 4]},
            ],
        }
        text = "\n".join(render_chart(block, 70, emoji=False))
        self.assertIn("● A  ● B", text)
        single = {"type": "chart", "kind": "line", "values": [2, 4, 8]}
        single_text = "\n".join(render_chart(single, 60, emoji=False))
        plot_rows = [line for line in single_text.splitlines() if "│" in line and "└" not in line]
        top_rows = [line for line in plot_rows if line.lstrip().startswith("8")]
        self.assertTrue(top_rows)
        self.assertGreaterEqual(top_rows[0].count("8"), 2)

    def test_narrow_default_height(self):
        block = {"type": "chart", "kind": "line", "values": [1, 4, 2, 6, 3]}
        wide = render_chart(block, 80, emoji=False)
        narrow = render_chart(block, 35, emoji=False)
        self.assertLess(len(narrow), len(wide))

    def test_heatmap(self):
        block = {
            "type": "chart",
            "kind": "heatmap",
            "rows": ["Mon", "Tue"],
            "columns": ["W1", "W2", "W3"],
            "values": [[0, 4, 8], [1, 5, 7]],
        }
        plain = "\n".join(render_chart(block, 60, emoji=False))
        for ch in ("░", "▒", "▓", "█"):
            self.assertIn(ch, plain)
        self.assertIn("Mon", plain)
        self.assertIn("W1", plain)
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        for ch in ("⬜", "🟨", "🟧", "🟥"):
            self.assertIn(ch, emoji_text)
        ascii_text = "\n".join(render_chart(block, 60, ascii_mode=True))
        self.assertIn("#", ascii_text)
        self.assertIn(":", ascii_text)
        wide_block = {
            "type": "chart",
            "kind": "heatmap",
            "rows": ["Mon", "Tue"],
            "columns": [f"C{index}" for index in range(12)],
            "values": [list(range(12)), list(range(12))],
        }
        narrow = "\n".join(render_chart(wide_block, 30, emoji=False))
        self.assertIn("columns hidden", narrow)
        for line in narrow.splitlines():
            self.assertLessEqual(len(line), 30)

    def test_donut(self):
        block = {
            "type": "chart",
            "kind": "donut",
            "items": [
                {"label": "Core", "value": 60},
                {"label": "Add-ons", "value": 40},
            ],
        }
        plain = "\n".join(render_chart(block, 60, emoji=False))
        self.assertIn("Core", plain)
        self.assertIn("60%", plain)
        self.assertIn("40%", plain)
        self.assertIn("█", plain)
        emoji_text = "\n".join(render_chart(block, 60, emoji=True))
        self.assertIn("🟦", emoji_text)
        self.assertIn("🟨", emoji_text)
        values_block = {"type": "chart", "kind": "donut", "labels": ["A", "B"], "values": [1, 3]}
        values_text = "\n".join(render_chart(values_block, 60, emoji=False))
        self.assertIn("25%", values_text)
        self.assertIn("75%", values_text)

    def test_new_chart_widths(self):
        charts = [
            {"type": "chart", "kind": "bar", "labels": ["A", "B"], "values": [10, 30], "target": 20, "show_share": True},
            {
                "type": "chart",
                "kind": "bar",
                "labels": ["A", "B"],
                "series": [{"name": "x", "values": [2, 3]}, {"name": "y", "values": [1, 2]}],
                "stacked": True,
            },
            {
                "type": "chart",
                "kind": "line",
                "labels": ["Jan", "Feb", "Mar"],
                "values": [1, 3, 2],
                "target": 2,
                "annotations": [{"label": "Peak", "x": "Feb", "y": 3}],
            },
            {
                "type": "chart",
                "kind": "heatmap",
                "rows": ["Mon", "Tue"],
                "columns": ["W1", "W2", "W3", "W4"],
                "values": [[0, 4, 8, 2], [1, 5, 7, 3]],
            },
            {
                "type": "chart",
                "kind": "donut",
                "items": [{"label": "A", "value": 2}, {"label": "B", "value": 3}, {"label": "C", "value": 1}],
            },
        ]
        for width in (20, 40, 70, 120):
            for ascii_mode in (False, True):
                for chart in charts:
                    with self.subTest(width=width, ascii=ascii_mode, kind=chart["kind"]):
                        text = render(chart, width, ascii_mode=ascii_mode)
                        assert_fits(self, text, width)
                        assert_no_ansi(self, text)


if __name__ == "__main__":
    unittest.main()
