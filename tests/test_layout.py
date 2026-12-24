import unittest

from support import assert_fits, assert_no_ansi, render, strip_ansi


def two_blocks(**block_overrides):
    left = {"type": "text", "title": "Left", "body": "left body"}
    right = {"type": "text", "title": "Right", "body": "right body"}
    left.update(block_overrides)
    return {
        "title": "Board",
        "layout": {"columns": 2},
        "blocks": [left, right],
    }


class LayoutTests(unittest.TestCase):
    def test_columns_place_blocks_side_by_side(self):
        text = render(two_blocks(), 80)
        lines = text.splitlines()
        title_line = next(line for line in lines if "─ Left " in line and "─ Right " in line)
        self.assertIn("╭─ Left ", title_line)
        self.assertIn("╭─ Right ", title_line)
        assert_fits(self, text, 80)

    def test_narrow_width_collapses_columns(self):
        text = render(two_blocks(), 40)
        left_line = next(line for line in text.splitlines() if "─ Left " in line)
        right_line = next(line for line in text.splitlines() if "─ Right " in line)
        self.assertNotIn("Right", left_line)
        self.assertNotIn("Left", right_line)
        self.assertFalse(left_line is right_line)
        assert_fits(self, text, 40)

    def test_span_fills_row(self):
        board = {
            "layout": {"columns": 2},
            "blocks": [
                {"type": "text", "title": "Wide", "body": "full width", "span": 2},
                {"type": "text", "title": "One", "body": "a"},
                {"type": "text", "title": "Two", "body": "b"},
            ],
        }
        text = render(board, 60)
        lines = text.splitlines()
        wide_line = next(line for line in lines if "─ Wide " in line)
        self.assertEqual(len(wide_line), 60)
        pair_line = next(line for line in lines if "─ One " in line)
        self.assertIn("─ Two ", pair_line)
        assert_fits(self, text, 60)

    def test_block_subtitle_and_board_subtitle(self):
        board = {
            "title": "Board title",
            "subtitle": "Board subtitle",
            "blocks": [
                {
                    "type": "text",
                    "title": "Panel",
                    "subtitle": "Panel kicker",
                    "body": "Body copy",
                }
            ],
        }
        text = render(board, 60)
        self.assertIn("Board title", text)
        self.assertIn("Board subtitle", text)
        lines = text.splitlines()
        panel_index = next(i for i, line in enumerate(lines) if "─ Panel " in line)
        self.assertIn("Panel kicker", lines[panel_index + 1])
        self.assertEqual(lines[panel_index + 2].strip("│ "), "")
        self.assertIn("Body copy", lines[panel_index + 3])

    def test_panel_title_and_style(self):
        block = {"type": "text", "title": "Framed", "body": "x"}
        round_text = render(block, 40)
        self.assertTrue(round_text.startswith("╭─ Framed "))
        heavy = render(block, 40, style="heavy")
        self.assertTrue(heavy.startswith("┏━ Framed "))
        double = render(block, 40, style="double")
        self.assertTrue(double.startswith("╔═ Framed "))
        ascii_text = render(block, 40, ascii_mode=True, style="heavy")
        self.assertTrue(ascii_text.startswith("+- Framed "))
        assert_no_ansi(self, round_text)

    def test_spacing_presets(self):
        board = {
            "blocks": [
                {"type": "text", "title": "A", "body": "a"},
                {"type": "text", "title": "B", "body": "b"},
            ]
        }
        compact = render(board, 50, spacing="compact")
        normal = render(board, 50, spacing="normal")
        cozy = render(board, 50, spacing="cozy")
        self.assertIn("╯\n╭", compact)
        self.assertNotIn("╯\n\n╭", compact)
        self.assertIn("╰" + "─" * 48 + "╯\n\n╭", normal)
        self.assertIn("╰" + "─" * 48 + "╯\n\n\n╭", cozy)
        # Cozy adds one blank interior row at top and bottom of each panel.
        self.assertGreater(len(cozy.splitlines()), len(normal.splitlines()))
        for text in (compact, normal, cozy):
            assert_fits(self, text, 50)

    def test_layout_widths_styles_and_spacing(self):
        board = two_blocks()
        board["blocks"][0]["span"] = 1
        for width in (20, 30, 40, 60, 80, 120):
            for ascii_mode in (False, True):
                for emoji in (False, True):
                    for style in ("round", "single", "double", "heavy"):
                        for spacing in ("compact", "normal", "cozy"):
                            with self.subTest(
                                width=width,
                                ascii=ascii_mode,
                                emoji=emoji,
                                style=style,
                                spacing=spacing,
                            ):
                                text = render(
                                    board,
                                    width,
                                    ascii_mode=ascii_mode,
                                    emoji=emoji,
                                    style=style,
                                    spacing=spacing,
                                )
                                assert_fits(self, text, width)
                                assert_no_ansi(self, text)

    def test_theme_keeps_layout(self):
        from gentui_lib.theme import resolve_theme

        theme = resolve_theme("ocean", explicit=True, mode="truecolor")
        plain = render(two_blocks(), 80)
        themed = render(two_blocks(), 80, theme=theme)
        self.assertIn("\x1b[", themed)
        self.assertEqual(strip_ansi(themed), plain)
        assert_fits(self, themed, 80)


if __name__ == "__main__":
    unittest.main()
