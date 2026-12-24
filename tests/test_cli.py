import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import ENTRY_SCRIPT, EXAMPLES_DIR, display_width, strip_ansi


def run_cli(args, stdin_text=None, env=None):
    return subprocess.run(
        [sys.executable, str(ENTRY_SCRIPT), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


BOARD = {
    "title": "Copy board",
    "blocks": [
        {"type": "text", "title": "Hello", "body": "World"},
        {"type": "progress", "label": "Build", "value": 50},
    ],
}


class CliTests(unittest.TestCase):
    def test_render_file_and_stdin(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "board.json"
            path.write_text(json.dumps(BOARD), encoding="utf-8")
            from_file = run_cli(["render", str(path), "--width", "60"])
            from_stdin = run_cli(["render", "-", "--width", "60"], stdin_text=json.dumps(BOARD))
        self.assertEqual(from_file.returncode, 0, from_file.stderr)
        self.assertEqual(from_stdin.returncode, 0, from_stdin.stderr)
        self.assertEqual(from_file.stdout, from_stdin.stdout)
        self.assertIn("Copy board", from_file.stdout)

    def test_examples_render(self):
        for name in ("tour.json", "charts.json", "table.json"):
            completed = run_cli(["render", str(EXAMPLES_DIR / name), "--width", "80"])
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertTrue(completed.stdout.strip())

    def test_emoji_default_and_no_emoji(self):
        decorated = run_cli(["render", str(EXAMPLES_DIR / "tour.json"), "--width", "80"])
        explicit = run_cli(
            ["render", str(EXAMPLES_DIR / "tour.json"), "--width", "80", "--emoji"]
        )
        plain = run_cli(
            ["render", str(EXAMPLES_DIR / "tour.json"), "--width", "80", "--no-emoji"]
        )
        self.assertEqual(decorated.returncode, 0)
        self.assertEqual(explicit.returncode, 0)
        self.assertEqual(plain.returncode, 0)
        self.assertNotIn("\x1b[", decorated.stdout)
        self.assertIn("🟢", decorated.stdout)
        self.assertEqual(explicit.stdout, decorated.stdout)
        self.assertNotIn("\x1b[", plain.stdout)
        self.assertNotIn("🟢", plain.stdout)
        self.assertEqual(strip_ansi(plain.stdout), plain.stdout)

    def test_ascii_option(self):
        completed = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--ascii"])
        self.assertEqual(completed.returncode, 0)
        self.assertNotIn("┌", completed.stdout)
        self.assertIn("+", completed.stdout)
        self.assertTrue(strip_ansi(completed.stdout).isascii())

    def test_errors(self):
        cases = [
            (["render", "-"], "not json", "invalid JSON"),
            (["render", "-"], "[]", "JSON object"),
            (["render", "-"], '{"type": "text"}', "'body' must be a string"),
            (["render", "/no/such/file.json"], None, "cannot read"),
        ]
        for args, stdin_text, expected in cases:
            with self.subTest(args=args, stdin=stdin_text):
                completed = run_cli(args, stdin_text=stdin_text)
                self.assertEqual(completed.returncode, 1)
                self.assertIn(expected, completed.stderr)
                self.assertEqual(completed.stdout, "")

    def test_bad_width(self):
        completed = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "0"])
        self.assertEqual(completed.returncode, 2)

    def test_columns_width_detection(self):
        board = {"type": "text", "body": "word " * 40}
        env = os.environ.copy()
        env["COLUMNS"] = "50"
        completed = run_cli(["render", "-"], stdin_text=json.dumps(board), env=env)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for line in completed.stdout.splitlines():
            self.assertLessEqual(display_width(line), 50)

    def test_deterministic(self):
        first = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "80"])
        second = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "80"])
        self.assertEqual(first.stdout, second.stdout)

    def test_copy_success(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            fake_bin = Path(temp_dir)
            capture_file = fake_bin / "clipboard.txt"
            script = fake_bin / "wl-copy"
            script.write_text("#!/bin/sh\ncat > \"$GENTUI_CLIPBOARD_FILE\"\n", encoding="utf-8")
            script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            env = os.environ.copy()
            env["WAYLAND_DISPLAY"] = "wayland-test"
            env["PATH"] = str(fake_bin) + os.pathsep + env.get("PATH", "")
            env["GENTUI_CLIPBOARD_FILE"] = str(capture_file)
            completed = run_cli(
                ["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--copy"],
                env=env,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(capture_file.read_text(encoding="utf-8"), completed.stdout)

    def test_copy_failure(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            env = os.environ.copy()
            env["PATH"] = temp_dir
            completed = run_cli(
                ["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--copy"],
                env=env,
            )
        self.assertEqual(completed.returncode, 1)
        self.assertIn("could not copy to clipboard", completed.stderr)
        self.assertTrue(completed.stdout.strip())


if __name__ == "__main__":
    unittest.main()
