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
            fake_body = "#!/bin/sh\ncat > \"$GENTUI_CLIPBOARD_FILE\"\n"
            for name in ("pbcopy", "wl-copy", "xclip", "xsel", "clip"):
                script = fake_bin / name
                script.write_text(fake_body, encoding="utf-8")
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


class NewCliTests(unittest.TestCase):
    def test_style_and_spacing_flags(self):
        heavy = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--style", "heavy", "--compact"])
        self.assertEqual(heavy.returncode, 0, heavy.stderr)
        self.assertIn("┏", heavy.stdout)
        normal = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60"])
        self.assertEqual(normal.returncode, 0)
        board = json.dumps({"blocks": [{"type": "text", "title": "A", "body": "a"}, {"type": "text", "title": "B", "body": "b"}]})
        compact = run_cli(["render", "-", "--width", "40", "--compact"], stdin_text=board)
        cozy = run_cli(["render", "-", "--width", "40", "--cozy"], stdin_text=board)
        self.assertNotIn("╯\n\n╭", compact.stdout)
        self.assertIn("╯\n\n\n╭", cozy.stdout)
        conflict = run_cli(["render", "-", "--width", "40", "--compact", "--cozy"], stdin_text=board)
        self.assertEqual(conflict.returncode, 2)

    def test_theme_flags_and_no_color(self):
        base = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji"])
        themed = run_cli(
            ["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji", "--theme", "midnight", "--color-mode", "truecolor"]
        )
        self.assertEqual(themed.returncode, 0, themed.stderr)
        self.assertIn("\x1b[", themed.stdout)
        self.assertIn("38;2;", themed.stdout)
        self.assertEqual(strip_ansi(themed.stdout), base.stdout)
        x8 = run_cli(
            ["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji", "--theme", "ocean", "--color-mode", "8"]
        )
        self.assertEqual(x8.returncode, 0)
        self.assertNotIn("38;2;", x8.stdout)
        self.assertNotIn("38;5;", x8.stdout)
        self.assertRegex(x8.stdout, r"\x1b\[[0-9;]*3[0-7][0-9;]*m")
        mono = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji", "--theme", "mono"])
        self.assertEqual(mono.returncode, 0)
        self.assertIn("\x1b[", mono.stdout)

        env = os.environ.copy()
        env["NO_COLOR"] = "1"
        env["GENTUI_THEME"] = "midnight"
        disabled = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji"], env=env)
        self.assertEqual(disabled.returncode, 0)
        self.assertNotIn("\x1b[", disabled.stdout)
        explicit = run_cli(
            ["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji", "--theme", "midnight"], env=env
        )
        self.assertEqual(explicit.returncode, 0)
        self.assertIn("\x1b[", explicit.stdout)
        env_no_color_flag = os.environ.copy()
        env_no_color_flag.pop("NO_COLOR", None)
        env_no_color_flag["GENTUI_THEME"] = "midnight"
        env_no_color_flag["COLORTERM"] = "truecolor"
        forced_off = run_cli(
            ["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji", "--no-color"], env=env_no_color_flag
        )
        self.assertEqual(forced_off.returncode, 0)
        self.assertNotIn("\x1b[", forced_off.stdout)
        from_env = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--width", "60", "--no-emoji"], env=env_no_color_flag)
        self.assertEqual(from_env.returncode, 0)
        self.assertIn("\x1b[", from_env.stdout)
        bad = run_cli(["render", str(EXAMPLES_DIR / "table.json"), "--theme", "neon"])
        self.assertEqual(bad.returncode, 2)

    def test_mermaid_theme_matches_plain_text(self):
        plain = run_cli(["mermaid", str(EXAMPLES_DIR / "mermaid-flow.mmd"), "--width", "70"])
        themed = run_cli(
            ["mermaid", str(EXAMPLES_DIR / "mermaid-flow.mmd"), "--width", "70", "--theme", "ocean", "--color-mode", "truecolor"]
        )
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertEqual(themed.returncode, 0, themed.stderr)
        self.assertIn("\x1b[", themed.stdout)
        self.assertEqual(strip_ansi(themed.stdout), plain.stdout)

    def test_csv_and_markdown_input(self):
        csv_text = "region,users,sales\nNorth,1200,30\nSouth,980,45\nEast,640,22\n"
        table = run_cli(["render", "-", "--width", "60", "--no-emoji"], stdin_text=csv_text)
        self.assertEqual(table.returncode, 0, table.stderr)
        self.assertIn("region", table.stdout)
        self.assertIn("1,200", table.stdout)
        chart = run_cli(
            ["render", "-", "--width", "60", "--no-emoji", "--chart", "bar", "--x", "region", "--y", "sales", "--title", "Sales by region"],
            stdin_text=csv_text,
        )
        self.assertEqual(chart.returncode, 0, chart.stderr)
        self.assertIn("Sales by region", chart.stdout)
        self.assertIn("South", chart.stdout)
        markdown = "| Region | Users | Growth |\n|:-------|------:|:------:|\n| North | 1,200 | +7% |\n| South | 980 | -2% |\n"
        md_table = run_cli(["render", "-", "--width", "60", "--no-emoji"], stdin_text=markdown)
        self.assertEqual(md_table.returncode, 0, md_table.stderr)
        self.assertIn("1,200", md_table.stdout)
        self.assertIn("+7%", md_table.stdout)
        md_chart = run_cli(
            ["render", "-", "--width", "60", "--no-emoji", "--chart", "line", "--x", "Region", "--y", "Users"],
            stdin_text=markdown,
        )
        self.assertEqual(md_chart.returncode, 0, md_chart.stderr)
        self.assertIn("North", md_chart.stdout)
        self.assertIn("South", md_chart.stdout)

    def test_csv_errors(self):
        csv_text = "region,users\nNorth,1200\n"
        cases = [
            (["render", "-", "--chart", "bar", "--x", "region"], csv_text, "--chart needs --x and --y"),
            (["render", "-", "--x", "region", "--y", "users"], csv_text, "require '--chart'"),
            (["render", "-", "--chart", "bar", "--x", "missing", "--y", "users"], csv_text, "unknown column"),
            (["render", "-", "--chart", "bar", "--x", "users", "--y", "region"], csv_text, "must be numeric"),
            (["render", "-", "--chart", "heatmap", "--x", "region", "--y", "users"], csv_text, "supports bar, line, scatter and donut"),
        ]
        for args, stdin_text, expected in cases:
            with self.subTest(args=args):
                completed = run_cli(args, stdin_text=stdin_text)
                self.assertEqual(completed.returncode, 1)
                self.assertIn(expected, completed.stderr)
        json_text = json.dumps({"type": "text", "body": "x"})
        mismatch = run_cli(["render", "-", "--chart", "bar", "--x", "a", "--y", "b"], stdin_text=json_text)
        self.assertEqual(mismatch.returncode, 1)
        self.assertIn("only apply to CSV or Markdown", mismatch.stderr)
        title_mismatch = run_cli(["render", "-", "--title", "x"], stdin_text=json_text)
        self.assertEqual(title_mismatch.returncode, 1)
        self.assertIn("--title only applies", title_mismatch.stderr)

    def test_template_command(self):
        listed = run_cli(["template", "list"])
        self.assertEqual(listed.returncode, 0, listed.stderr)
        for name in ("dashboard", "weekly-report", "comparison", "project-plan", "release-notes", "incident-summary", "showcase"):
            self.assertIn(name, listed.stdout)
        printed = run_cli(["template", "dashboard"])
        self.assertEqual(printed.returncode, 0, printed.stderr)
        data = json.loads(printed.stdout)
        self.assertEqual(data["layout"]["columns"], 2)
        rendered = run_cli(["render", "-", "--width", "80", "--no-emoji"], stdin_text=printed.stdout)
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertIn("Weekly dashboard", rendered.stdout)
        missing = run_cli(["template", "nope"])
        self.assertEqual(missing.returncode, 1)
        self.assertIn("unknown template", missing.stderr)

    def test_demo_command(self):
        completed = run_cli(["demo", "--width", "80", "--no-emoji"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("gentui showcase", completed.stdout)
        self.assertIn("Weekly numbers", completed.stdout)
        self.assertIn("Service health", completed.stdout)
        self.assertNotIn("\x1b[", completed.stdout)
        for line in completed.stdout.splitlines():
            self.assertLessEqual(display_width(line), 80)
        themed = run_cli(["demo", "--width", "80", "--no-emoji", "--theme", "midnight"])
        self.assertEqual(themed.returncode, 0, themed.stderr)
        self.assertIn("\x1b[", themed.stdout)
        self.assertEqual(strip_ansi(themed.stdout), completed.stdout)


if __name__ == "__main__":
    unittest.main()
