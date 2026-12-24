import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from support import ROOT


def load_bump_script():
    path = ROOT / "scripts" / "bump_version.py"
    spec = importlib.util.spec_from_file_location("bump_version", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BumpVersionTests(unittest.TestCase):
    def setUp(self):
        self.script = load_bump_script()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for relative in [*self.script.JSON_FILES, self.script.INIT_FILE]:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / relative, target)
        self.current = self.script.current_version(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_bump_is_minor(self):
        major, minor, _ = (int(piece) for piece in self.current.split("."))
        self.assertEqual(
            self.script.next_version(self.current, None),
            f"{major}.{minor + 1}.0",
        )

    def test_bump_and_check(self):
        target = self.script.next_version(self.current, None)
        self.script.write_version(target, self.root)
        self.assertEqual(self.script.read_versions(self.root), {
            relative: target
            for relative in [*self.script.JSON_FILES, self.script.INIT_FILE]
        })
        self.script.check_version(f"v{target}", self.root)
        with self.assertRaises(SystemExit):
            self.script.check_version("9.9.9", self.root)

    def test_explicit_version_and_invalid(self):
        self.assertEqual(self.script.next_version("0.1.0", "1.2.3"), "1.2.3")
        self.assertEqual(self.script.next_version("0.1.0", "major"), "1.0.0")
        self.assertEqual(self.script.next_version("1.2.3", "patch"), "1.2.4")
        with self.assertRaises(SystemExit):
            self.script.next_version("0.1.0", "1.2")

    def test_repo_versions_agree(self):
        current = self.script.current_version()
        self.assertRegex(current, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
