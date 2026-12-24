import unittest

from support import render, strip_ansi
from gentui_lib.theme import (
    COLOR_MODES,
    THEME_NAMES,
    THEMES,
    detect_depth,
    resolve_theme,
    rgb_to_256,
    theme_from_env,
)


class ThemeTests(unittest.TestCase):
    def test_theme_names_and_roles(self):
        self.assertEqual(THEME_NAMES, ("midnight", "paper", "ocean", "mono"))
        required = ("accent", "title", "border", "dim", "header", "total", "up", "down", "neutral", "warn", "info", "ok", "error")
        for name in THEME_NAMES:
            theme = THEMES[name]
            for role in required:
                self.assertIn(role, theme.roles, f"{name} misses {role}")
            self.assertEqual(len(theme.series), 8)

    def test_rgb_helpers(self):
        theme = resolve_theme("midnight", explicit=True, mode="truecolor")
        self.assertIsInstance(theme.rgb("title"), tuple)
        self.assertIsInstance(theme.series_rgb(0), tuple)
        for name in THEME_NAMES:
            self.assertEqual(len(THEMES[name].roles), len(THEMES[name].roles))

    def test_rgb_to_256(self):
        self.assertEqual(rgb_to_256((0, 0, 0)), 16)
        self.assertEqual(rgb_to_256((255, 255, 255)), 231)
        self.assertEqual(rgb_to_256((255, 0, 0)), 196)
        self.assertEqual(rgb_to_256((128, 128, 128)), 244)
        for red in (0, 64, 128, 192, 255):
            self.assertTrue(0 <= rgb_to_256((red, red // 2, 255 - red)) <= 255)

    def test_detect_depth(self):
        self.assertEqual(detect_depth("truecolor", {}), "truecolor")
        self.assertEqual(detect_depth("256", {}), "256")
        self.assertEqual(detect_depth("16", {}), "16")
        self.assertEqual(detect_depth("8", {}), "8")
        self.assertEqual(detect_depth("auto", {"COLORTERM": "truecolor"}), "truecolor")
        self.assertEqual(detect_depth("auto", {"COLORTERM": "24bit"}), "truecolor")
        self.assertEqual(detect_depth("auto", {"TERM": "xterm-256color"}), "256")
        self.assertEqual(detect_depth("auto", {"TERM": "xterm"}), "8")
        self.assertEqual(detect_depth(None, {}), "8")
        self.assertEqual(COLOR_MODES, ("auto", "truecolor", "256", "16", "8"))

    def test_depth_codes(self):
        truecolor = resolve_theme("ocean", explicit=True, mode="truecolor")
        text = truecolor.paint("title", "Hi")
        self.assertIn("38;2;", text)
        self.assertIn("\x1b[0m", text)
        x256 = resolve_theme("ocean", explicit=True, mode="256")
        self.assertIn("38;5;", x256.paint("accent", "Hi"))
        x16 = resolve_theme("ocean", explicit=True, mode="16")
        self.assertRegex(x16.paint("accent", "Hi"), r"\x1b\[[0-9;]*(30|34|36|90|94|96)[0-9;]*m")
        x8 = resolve_theme("ocean", explicit=True, mode="8")
        eight = x8.paint("accent", "Hi")
        self.assertRegex(eight, r"\x1b\[[0-9;]*(30|31|32|33|34|35|36|37)[0-9;]*m")
        self.assertNotIn("38;", eight)
        mono = resolve_theme("mono", explicit=True, mode="truecolor")
        self.assertIn("\x1b[", mono.paint("title", "Hi"))
        total = truecolor.paint("total", "row")
        self.assertIn("48;2;", total)

    def test_no_color_rules(self):
        env = {"NO_COLOR": "1", "GENTUI_THEME": "midnight"}
        self.assertIsNone(theme_from_env(None, env=env))
        self.assertIsNotNone(theme_from_env("midnight", env=env))
        self.assertIsNone(theme_from_env("midnight", disabled=True, env=env))
        self.assertIsNotNone(theme_from_env(None, env={"GENTUI_THEME": "ocean", "COLORTERM": "truecolor"}))
        self.assertIsNone(theme_from_env(None, env={}))
        with self.assertRaises(ValueError):
            resolve_theme("nope", explicit=True)

    def test_paint_key(self):
        theme = resolve_theme("midnight", explicit=True, mode="truecolor")
        self.assertIn("\x1b[", theme.paint_key("node", "A"))
        self.assertIn("\x1b[", theme.paint_key("section:2", "x"))
        self.assertEqual(theme.paint_key("unknown", "x"), "x")
        self.assertIn("38;2;", theme.paint_key("class:foo", "x"))

    def test_themed_render_is_ansi_only_change(self):
        board = {
            "title": "Board",
            "subtitle": "Sub",
            "blocks": [
                {
                    "type": "table",
                    "title": "Table",
                    "columns": [{"key": "a", "label": "A"}, {"key": "b", "label": "B", "type": "number"}],
                    "rows": [{"a": "x", "b": 1}, {"a": "y", "b": 2}],
                    "totals": {"b": 3},
                },
                {"type": "chart", "kind": "line", "title": "Line", "labels": ["a", "b"], "values": [1, 2]},
                {"type": "text", "style": "warn", "title": "Warn", "body": "careful", "action": "act"},
            ],
        }
        for name in THEME_NAMES:
            for mode in ("truecolor", "256", "16", "8"):
                with self.subTest(theme=name, mode=mode):
                    theme = resolve_theme(name, explicit=True, mode=mode)
                    plain = render(board, 70, emoji=True)
                    themed = render(board, 70, emoji=True, theme=theme)
                    self.assertIn("\x1b[", themed)
                    self.assertEqual(strip_ansi(themed), plain)


if __name__ == "__main__":
    unittest.main()
