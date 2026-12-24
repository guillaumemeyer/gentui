import importlib.util
import json
import unittest

from support import SKILL_DIR, VENDOR_DIR


def load_vendor_module():
    path = SKILL_DIR / "scripts" / "update_vendor.py"
    spec = importlib.util.spec_from_file_location("update_vendor", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class VendorTests(unittest.TestCase):
    def test_vendor_check_passes(self):
        update_vendor = load_vendor_module()
        self.assertEqual(update_vendor.check_vendor(), [])

    def test_metadata_matches_package(self):
        meta = json.loads((VENDOR_DIR / "VENDOR.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["package"], "termaid")
        self.assertEqual(meta["tag"], "v0.16.0")
        self.assertEqual(meta["version"], "0.16.0")
        self.assertEqual(len(meta["sha256"]), 64)
        self.assertEqual(len(meta["license_sha256"]), 64)
        init_file = VENDOR_DIR / "termaid" / "__init__.py"
        self.assertIn('__version__ = "0.16.0"', init_file.read_text(encoding="utf-8"))

    def test_license_present(self):
        license_text = (VENDOR_DIR / "LICENSE.termaid").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Fabio Souto", license_text)

    def test_vendor_reference_matches_metadata(self):
        meta = json.loads((VENDOR_DIR / "VENDOR.json").read_text(encoding="utf-8"))
        reference = (SKILL_DIR / "references" / "vendor.md").read_text(encoding="utf-8")
        self.assertIn(meta["tag"], reference)
        self.assertIn(meta["version"], reference)
        self.assertIn(meta["sha256"], reference)

    def test_no_cache_files_in_vendor(self):
        for path in VENDOR_DIR.rglob("*"):
            self.assertNotEqual(path.suffix, ".pyc")
            self.assertNotEqual(path.name, "__pycache__")


if __name__ == "__main__":
    unittest.main()
