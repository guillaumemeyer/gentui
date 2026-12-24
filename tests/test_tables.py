import unittest

from support import assert_fits, assert_no_ansi, render
from gentui_lib.tables import render_table


class TableTests(unittest.TestCase):
    def make_table(self, **extra):
        block = {
            "type": "table",
            "columns": [
                {"key": "name", "label": "Name"},
                {"key": "sales", "label": "Sales", "type": "number"},
                {"key": "note", "label": "Note"},
            ],
            "rows": [
                {"name": "North", "sales": 1200, "note": "steady"},
                {"name": "South", "sales": 980, "note": "growing"},
            ],
            "totals": {"sales": 2180},
        }
        block.update(extra)
        return block

    def test_box_table(self):
        output = "\n".join(render_table(self.make_table(), 80, emoji=False))
        self.assertIn("┌", output)
        self.assertIn("┐", output)
        self.assertIn("│ North", output)
        self.assertIn("1,200", output)
        self.assertIn("Total", output)
        self.assertIn("2,180", output)

    def test_ascii_table(self):
        output = "\n".join(render_table(self.make_table(), 80, ascii_mode=True))
        self.assertIn("+", output)
        self.assertNotIn("┌", output)
        self.assertNotIn("│", output)
        self.assertNotIn("─", output)
        self.assertIn("| North", output)

    def test_max_rows_note(self):
        block = self.make_table(
            rows=[{"name": f"R{i}", "sales": i, "note": ""} for i in range(5)],
            max_rows=2,
            totals=None,
        )
        block.pop("totals")
        output = "\n".join(render_table(block, 80))
        self.assertIn("… 3 more rows", output)
        self.assertNotIn("R3", output)

    def test_totals_label(self):
        block = self.make_table(total_label="Sum")
        output = "\n".join(render_table(block, 80))
        self.assertIn("Sum", output)
        self.assertNotIn("Total", output)

    def test_narrow_drops_columns(self):
        output = "\n".join(render_table(self.make_table(), 12))
        self.assertIn("columns", output)
        self.assertIn("hidden", output)
        for line in output.splitlines():
            self.assertLessEqual(len(line), 12)

    def test_very_narrow_single_column(self):
        output = "\n".join(render_table(self.make_table(), 8))
        self.assertTrue(output)
        for line in output.splitlines():
            self.assertLessEqual(len(line), 8)

    def test_width_limit_with_wide_chars(self):
        block = {
            "type": "table",
            "columns": [{"key": "name"}, {"key": "value"}],
            "rows": [{"name": "你好世界你好世界", "value": "😀😀😀😀"}],
        }
        for width in (20, 30, 40, 80, 120):
            text = render(block, width=width)
            assert_fits(self, text, width)
            assert_no_ansi(self, text)

    def test_deterministic(self):
        block = self.make_table()
        self.assertEqual(render(block, 60), render(block, 60))


class TableFeatureTests(unittest.TestCase):
    def cell_block(self):
        return {
            "type": "table",
            "columns": [
                {"key": "service", "label": "Service"},
                {"key": "status", "label": "Status", "type": "status", "group": "Health"},
                {"key": "change", "label": "Change", "type": "delta", "group": "Health"},
                {"key": "load", "label": "Load", "type": "bar", "max": 100, "group": "Capacity"},
                {"key": "trend", "label": "Trend", "type": "sparkline", "group": "Capacity"},
                {"key": "tier", "label": "Tier", "type": "badge"},
            ],
            "rows": [
                {"service": "Payments", "status": "ok", "change": "+4.2%", "load": 82, "trend": [1, 2, 3, 4], "tier": "critical"},
                {"service": "Reports", "status": "failed", "change": "-1.1%", "load": 38, "trend": [4, 3, 2, 1], "tier": "standard"},
            ],
            "totals": {"load": 120},
        }

    def test_table_cell_types_plain(self):
        output = "\n".join(render_table(self.cell_block(), 110, emoji=False))
        self.assertIn("▲ +4.2%", output)
        self.assertIn("▼ -1.1%", output)
        self.assertIn("▲ ok", output)
        self.assertIn("▼ failed", output)
        self.assertIn("████████░░ 82", output)
        self.assertIn("▁▃▆█", output)
        self.assertIn("▐ critical ▌", output)
        self.assertIn("▐ standard ▌", output)
        self.assertIn("120", output)

    def test_table_cell_types_emoji_and_ascii(self):
        emoji_text = "\n".join(render_table(self.cell_block(), 120, emoji=True))
        self.assertIn("🟢", emoji_text)
        self.assertIn("🔴", emoji_text)
        self.assertIn("🟩", emoji_text)
        self.assertIn("⬜", emoji_text)
        ascii_text = "\n".join(render_table(self.cell_block(), 110, ascii_mode=True))
        self.assertIn("^ +4.2%", ascii_text)
        self.assertIn("v failed", ascii_text)
        self.assertIn("#", ascii_text)
        self.assertIn("[critical]", ascii_text)
        self.assertIn("_", ascii_text)

    def test_grouped_headers_and_double_rules(self):
        lines = render_table(self.cell_block(), 110, emoji=False)
        self.assertIn("Health", lines[1])
        self.assertIn("Capacity", lines[1])
        self.assertTrue(any("╞" in line and "╪" in line for line in lines))
        self.assertTrue(any("Service" in line and "Status" in line for line in lines))

    def test_table_theme_keeps_text(self):
        from support import strip_ansi
        from gentui_lib.theme import resolve_theme

        block = self.cell_block()
        theme = resolve_theme("midnight", explicit=True, mode="truecolor")
        plain = render(block, 110)
        themed = render(block, 110, theme=theme)
        self.assertIn("48;2;", themed)
        self.assertEqual(strip_ansi(themed), plain)

    def test_cell_types_widths(self):
        block = self.cell_block()
        for width in (20, 40, 80, 120):
            for ascii_mode in (False, True):
                text = render(block, width, ascii_mode=ascii_mode)
                assert_fits(self, text, width)


if __name__ == "__main__":
    unittest.main()
