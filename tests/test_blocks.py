import unittest

from support import assert_fits, assert_no_ansi, render, strip_ansi


class BlockTests(unittest.TestCase):
    def test_timeline(self):
        block = {
            "type": "timeline",
            "items": [
                {"date": "2026-01", "title": "Launch", "detail": "Ship it"},
                {"date": "2026-02", "title": "Iterate"},
            ],
        }
        text = render(block, 60)
        self.assertIn("2026-01", text)
        self.assertIn("Launch", text)
        self.assertIn("Ship it", text)
        self.assertIn("●", text)
        ascii_text = render(block, 60, ascii_mode=True)
        self.assertNotIn("●", ascii_text)
        self.assertIn("*", ascii_text)

    def test_timeline_no_dates(self):
        text = render({"type": "timeline", "items": [{"title": "One"}, {"title": "Two"}]}, 40)
        self.assertIn("● One", text)
        self.assertIn("● Two", text)

    def test_photos(self):
        block = {
            "type": "photos",
            "items": [
                {"title": "Shot", "credit": "Photo: Jane", "url": "https://example.com/a"}
            ],
        }
        text = render(block, 80)
        self.assertIn("Shot", text)
        self.assertIn("Photo: Jane", text)
        self.assertIn("https://example.com/a", text)
        self.assertIn("╭", text)

    def test_sources(self):
        block = {
            "type": "sources",
            "items": [
                {"title": "First", "url": "https://one.example", "note": "Note one"},
                {"title": "Second", "url": "https://two.example"},
            ],
        }
        text = render(block, 80)
        self.assertIn("[1] First", text)
        self.assertIn("[2] Second", text)
        self.assertIn("Note one", text)

    def test_flow_vertical_and_branch(self):
        block = {
            "type": "flow",
            "steps": [
                {"id": "a", "label": "Start"},
                {"id": "b", "label": "Check"},
                {"id": "c", "label": "Done"},
            ],
            "edges": [
                {"from": "a", "to": "b"},
                {"from": "b", "to": "c", "label": "yes"},
            ],
        }
        text = render(block, 80)
        self.assertIn("│ Start", text)
        self.assertIn("▼", text)
        self.assertIn("yes", text)
        ascii_text = render(block, 80, ascii_mode=True)
        self.assertNotIn("▼", ascii_text)
        self.assertIn("v", ascii_text)

        branch = {
            "type": "flow",
            "steps": [
                {"id": "a", "label": "Start"},
                {"id": "b", "label": "Left"},
                {"id": "c", "label": "Right"},
            ],
            "edges": [
                {"from": "a", "to": "b", "label": "yes"},
                {"from": "a", "to": "c", "label": "no"},
            ],
        }
        branch_text = render(branch, 80)
        self.assertIn("├─ yes ─▶ Left", branch_text)
        self.assertIn("└─ no ─▶ Right", branch_text)

    def test_flow_edge_to_non_next_step(self):
        block = {
            "type": "flow",
            "steps": [
                {"id": "a", "label": "A"},
                {"id": "b", "label": "B"},
                {"id": "c", "label": "C"},
            ],
            "edges": [{"from": "a", "to": "c"}],
        }
        text = render(block, 80)
        self.assertIn("──▶ C", text)
        self.assertIn("│ A", text)

    def test_progress_kinds(self):
        block = {
            "type": "progress",
            "items": [
                {"label": "Build", "value": 72},
                {"label": "Review", "value": 35, "kind": "ring"},
                {"label": "Launch", "value": 0.8, "max": 1, "kind": "gauge"},
            ],
        }
        text = render(block, 80)
        self.assertIn("Build", text)
        self.assertIn("72%", text)
        self.assertIn("35%", text)
        self.assertIn("(◔)", text)
        self.assertIn("[", text)
        self.assertIn("80%", text)
        ascii_text = render(block, 80, ascii_mode=True)
        self.assertNotIn("█", ascii_text)
        self.assertNotIn("░", ascii_text)
        self.assertIn("#", ascii_text)

    def test_progress_clamps(self):
        text = render({"type": "progress", "label": "Over", "value": 150}, 80)
        self.assertIn("100%", text)
        text = render({"type": "progress", "label": "Under", "value": -5}, 80)
        self.assertIn("0%", text)

    def test_tiles_wrap(self):
        block = {
            "type": "tiles",
            "items": [
                {"label": "One", "value": "$1", "detail": "+1%", "tone": "up"},
                {"label": "Two", "value": 2, "detail": "-2%", "tone": "down"},
                {"label": "Three", "value": "3", "tone": "neutral"},
            ],
        }
        wide = render(block, 100)
        self.assertEqual(wide.count("╭"), 3)
        self.assertEqual(len(wide.splitlines()), 5)
        narrow = render(block, 20)
        self.assertGreater(narrow.count("╭"), 1)
        assert_fits(self, narrow, 20)

    def test_text_styles(self):
        plain = render({"type": "text", "body": "hello world"}, 80)
        self.assertEqual(plain, "hello world\n")
        note = render({"type": "text", "style": "note", "body": "hello"}, 80)
        self.assertIn("│ hello", note)
        ascii_note = render({"type": "text", "style": "note", "body": "hello"}, 80, ascii_mode=True)
        self.assertIn("| hello", ascii_note)

    def test_tiles_and_progress_emoji(self):
        tiles = {
            "type": "tiles",
            "items": [
                {"label": "Up", "value": 1, "detail": "+1", "tone": "up"},
                {"label": "Down", "value": 2, "detail": "-1", "tone": "down"},
            ],
        }
        emoji_tiles = render(tiles, 80, emoji=True)
        self.assertIn("🟢", emoji_tiles)
        self.assertIn("🔴", emoji_tiles)
        self.assertNotIn("🟦", emoji_tiles)
        self.assertIn("╭", emoji_tiles)
        self.assertNotIn("\x1b", emoji_tiles)
        progress = {"type": "progress", "label": "Build", "value": 50}
        plain_progress = render(progress, 80)
        emoji_progress = render(progress, 80, emoji=True)
        self.assertIn("🟩", emoji_progress)
        self.assertNotIn("\x1b", emoji_progress)
        self.assertNotIn("🟩", plain_progress)

    def test_control_characters_stripped(self):
        block = {
            "type": "text",
            "title": "\x1b[31mBad\x1b[0m\x1b]52;c;x\x07",
            "body": "safe\x00 text",
        }
        text = render(block, 80)
        assert_no_ansi(self, text)
        self.assertIn("Bad", text)
        self.assertIn("safe text", text)

    def test_widths_all_blocks(self):
        blocks = [
            {"type": "timeline", "items": [{"date": "2026-01-01", "title": "A long title here", "detail": "Detail text that wraps across lines"}]},
            {"type": "photos", "items": [{"title": "Photo title", "credit": "Credit", "url": "https://example.com/long/path"}]},
            {"type": "sources", "items": [{"title": "Source title", "url": "https://example.com/path", "note": "Some note"}]},
            {"type": "flow", "steps": [{"label": "Step one", "detail": "Detail"}, {"label": "Step two"}], "edges": [{"from": "0", "to": "1"}]},
            {"type": "progress", "items": [{"label": "Long label name here", "value": 50}, {"label": "Ring", "value": 80, "kind": "ring"}]},
            {"type": "tiles", "items": [{"label": "Revenue", "value": "$89,000", "detail": "+7%", "tone": "up"}, {"label": "Users", "value": 12450}]},
            {"type": "text", "style": "note", "body": "Long paragraph text " * 8},
        ]
        for width in (20, 40, 80, 120):
            for ascii_mode in (False, True):
                for emoji in (False, True):
                    for block in blocks:
                        text = render(block, width, ascii_mode=ascii_mode, emoji=emoji)
                        assert_fits(self, text, width)
                        assert_no_ansi(self, text)

    def test_deterministic(self):
        block = {"type": "flow", "steps": [{"label": "A"}, {"label": "B"}], "edges": [{"from": "0", "to": "1"}]}
        self.assertEqual(render(block, 60), render(block, 60))


if __name__ == "__main__":
    unittest.main()
