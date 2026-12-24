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
        self.assertIn("... 3 more rows", output)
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


if __name__ == "__main__":
    unittest.main()
