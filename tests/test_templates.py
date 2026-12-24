import json
import unittest

from support import SKILL_DIR, assert_fits, assert_no_ansi, render, strip_ansi
from gentui_lib.schema import BLOCK_TYPES, CHART_KINDS, validate_document
from gentui_lib.theme import resolve_theme

TEMPLATE_DIR = SKILL_DIR / "templates"
EXPECTED = {
    "dashboard",
    "weekly-report",
    "comparison",
    "project-plan",
    "release-notes",
    "incident-summary",
    "showcase",
}


class TemplateTests(unittest.TestCase):
    def load_templates(self):
        return {
            path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(TEMPLATE_DIR.glob("*.json"))
        }

    def test_expected_templates_present_and_valid(self):
        templates = self.load_templates()
        self.assertTrue(EXPECTED.issubset(set(templates)), set(templates))
        for name, data in templates.items():
            with self.subTest(template=name):
                validate_document(data)

    def test_templates_render_and_fit(self):
        templates = self.load_templates()
        for name, data in templates.items():
            for width in (40, 80, 120):
                for ascii_mode in (False, True):
                    for emoji in (False, True):
                        with self.subTest(name=name, width=width, ascii=ascii_mode, emoji=emoji):
                            text = render(data, width, ascii_mode=ascii_mode, emoji=emoji)
                            assert_fits(self, text, width)
                            assert_no_ansi(self, text)
                            if ascii_mode:
                                self.assertTrue(text.isascii(), name)

    def test_templates_theme_keeps_layout(self):
        templates = self.load_templates()
        theme = resolve_theme("paper", explicit=True, mode="256")
        for name, data in templates.items():
            with self.subTest(template=name):
                plain = render(data, 90, emoji=True)
                themed = render(data, 90, emoji=True, theme=theme)
                self.assertIn("\x1b[", themed)
                self.assertEqual(strip_ansi(themed), plain)
                assert_fits(self, themed, 90)

    def test_showcase_covers_every_block_and_chart_kind(self):
        data = self.load_templates()["showcase"]
        block_types = {block["type"] for block in data["blocks"]}
        chart_kinds = {
            block["kind"]
            for block in data["blocks"]
            if block["type"] == "chart"
        }
        table_types = {
            column.get("type", "text")
            for block in data["blocks"]
            if block["type"] == "table"
            for column in block["columns"]
        }
        text_styles = {
            block.get("style", "plain")
            for block in data["blocks"]
            if block["type"] == "text"
        }
        self.assertTrue(set(BLOCK_TYPES).issubset(block_types))
        self.assertTrue(set(CHART_KINDS).issubset(chart_kinds))
        self.assertTrue({"text", "number", "delta", "status", "bar", "sparkline", "badge"}.issubset(table_types))
        self.assertTrue({"plain", "note", "info", "ok", "warn", "error"}.issubset(text_styles))

    def test_templates_use_layout_and_groups(self):
        templates = self.load_templates()
        self.assertEqual(templates["dashboard"]["layout"]["columns"], 2)
        self.assertIn("span", templates["dashboard"]["blocks"][0])
        comparison_columns = templates["comparison"]["blocks"][0]["columns"]
        self.assertTrue(any(column.get("group") for column in comparison_columns))


if __name__ == "__main__":
    unittest.main()
