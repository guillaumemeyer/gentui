import unittest

from support import display_width, strip_ansi  # noqa: F401
from gentui_lib.width import pad, sanitize, truncate, wrap_text


class WidthTests(unittest.TestCase):
    def test_ascii_width(self):
        self.assertEqual(display_width("hello"), 5)
        self.assertEqual(display_width(""), 0)

    def test_wide_cjk(self):
        self.assertEqual(display_width("你好"), 4)
        self.assertEqual(display_width("a你b"), 4)

    def test_combining_mark(self):
        self.assertEqual(display_width("e\u0301"), 1)

    def test_common_emoji(self):
        self.assertEqual(display_width("😀"), 2)
        self.assertEqual(display_width("a😀b"), 4)

    def test_box_chars_are_single_width(self):
        self.assertEqual(display_width("┌─┐"), 3)
        self.assertEqual(display_width("●▼▶"), 3)

    def test_ansi_ignored(self):
        self.assertEqual(display_width("\x1b[31mred\x1b[0m"), 3)
        self.assertEqual(strip_ansi("\x1b[1;36mhi\x1b[0m"), "hi")

    def test_sanitize_removes_control_sequences(self):
        raw = "\x1b[31mred\x1b[0m\x1b]52;c;YWJj\x07\x00ok\ttab\r\nnext"
        cleaned = sanitize(raw)
        self.assertNotIn("\x1b", cleaned)
        self.assertNotIn("\x00", cleaned)
        self.assertIn("red", cleaned)
        self.assertIn("tab", cleaned)
        self.assertIn("\nnext", cleaned)
        self.assertNotIn("\r", cleaned)

    def test_truncate(self):
        self.assertEqual(truncate("hello", 10), "hello")
        self.assertEqual(truncate("hello world", 8), "hello w…")
        self.assertLessEqual(display_width(truncate("hello world", 8)), 8)
        self.assertEqual(truncate("hello world", 8, "..."), "hello...")
        self.assertEqual(truncate("abc", 0), "")
        self.assertEqual(truncate("你好世界", 5), "你好…")
        self.assertLessEqual(display_width(truncate("你好世界", 5)), 5)

    def test_pad(self):
        self.assertEqual(pad("x", 5), "x    ")
        self.assertEqual(pad("x", 5, "right"), "    x")
        self.assertEqual(pad("x", 5, "center"), "  x  ")
        self.assertEqual(pad("你好", 5), "你好 ")

    def test_wrap_text(self):
        wrapped = wrap_text("one two three four", 9)
        self.assertEqual(wrapped, ["one two", "three", "four"])
        for line in wrapped:
            self.assertLessEqual(display_width(line), 9)

    def test_wrap_preserves_newlines(self):
        self.assertEqual(wrap_text("a\n\nb", 10), ["a", "", "b"])

    def test_wrap_long_word(self):
        wrapped = wrap_text("abcdefghij", 4)
        self.assertEqual(wrapped, ["abcd", "efgh", "ij"])

    def test_wrap_cjk_width(self):
        wrapped = wrap_text("你好世界你好", 4)
        for line in wrapped:
            self.assertLessEqual(display_width(line), 4)
        self.assertEqual("".join(wrapped), "你好世界你好")


if __name__ == "__main__":
    unittest.main()
