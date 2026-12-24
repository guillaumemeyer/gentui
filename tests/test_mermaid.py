import subprocess
import sys
import unittest

from support import ENTRY_SCRIPT, EXAMPLES_DIR, assert_fits, render
from gentui_lib.mermaid_adapter import render_mermaid

DIAGRAMS = {
    "flowchart": "graph TD\nA[Start]-->B{OK?}\nB-->|Yes|C[Done]",
    "sequence": "sequenceDiagram\nAlice->>Bob: Hello\nBob-->>Alice: Hi",
    "pie": 'pie title Pets\n"Dogs": 386\n"Cats": 85',
    "state": "stateDiagram-v2\n[*] --> Idle\nIdle --> Done: go\nDone --> [*]",
    "class": "classDiagram\nclass Animal {\n  +String name\n}\nclass Dog\nAnimal <|-- Dog",
    "er": "erDiagram\nCUSTOMER ||--o{ ORDER : places",
    "gantt": "gantt\n  title Plan\n  dateFormat YYYY-MM-DD\n  section Build\n  Task :a1, 2026-01-01, 5d",
    "mindmap": "mindmap\n  root\n    A\n    B",
}


class MermaidTests(unittest.TestCase):
    def test_core_diagram_types(self):
        for name, source in DIAGRAMS.items():
            with self.subTest(diagram=name):
                lines = render_mermaid({"type": "mermaid", "source": source}, 80)
                text = "\n".join(lines)
                self.assertTrue(text.strip())
                self.assertNotIn("could not render", text)
                for line in lines:
                    self.assertLessEqual(len(line), 80)

    def test_ascii_mode(self):
        lines = render_mermaid(
            {"type": "mermaid", "source": DIAGRAMS["flowchart"]},
            60,
            ascii_mode=True,
        )
        text = "\n".join(lines)
        self.assertNotIn("could not render", text)
        for ch in ("┌", "│", "─", "►"):
            self.assertNotIn(ch, text)

    def test_width_limit(self):
        for width in (40, 80, 120):
            for name, source in DIAGRAMS.items():
                text = render({"type": "mermaid", "source": source}, width=width)
                assert_fits(self, text, width)

    def test_invalid_source_falls_back(self):
        lines = render_mermaid({"type": "mermaid", "source": "not a diagram\nx -->"}, 60)
        text = "\n".join(lines)
        self.assertIn("[mermaid] could not render:", text)
        self.assertIn("not a diagram", text)

    def test_empty_source(self):
        lines = render_mermaid({"type": "mermaid", "source": "   "}, 60)
        self.assertEqual(lines, ["[mermaid] empty source"])

    def test_cli_mermaid_file(self):
        command = [
            sys.executable,
            str(ENTRY_SCRIPT),
            "mermaid",
            str(EXAMPLES_DIR / "mermaid-flow.mmd"),
            "--width",
            "80",
        ]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Start", completed.stdout)
        self.assertNotIn("could not render", completed.stdout)

    def test_cli_mermaid_stdin(self):
        command = [
            sys.executable,
            str(ENTRY_SCRIPT),
            "mermaid",
            "-",
            "--width",
            "60",
        ]
        completed = subprocess.run(
            command,
            input=DIAGRAMS["sequence"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Alice", completed.stdout)


if __name__ == "__main__":
    unittest.main()
