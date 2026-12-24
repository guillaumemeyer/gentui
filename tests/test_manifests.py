import json
import unittest

from support import EXAMPLES_DIR, PLUGIN_DIR, ROOT, SKILL_DIR, VENDOR_DIR

MANIFESTS = [
    PLUGIN_DIR / "plugin.json",
    PLUGIN_DIR / ".claude-plugin" / "plugin.json",
    PLUGIN_DIR / ".codex-plugin" / "plugin.json",
]
MARKETPLACES = [
    ROOT / ".grok-plugin" / "marketplace.json",
    ROOT / ".claude-plugin" / "marketplace.json",
    ROOT / ".agents" / "plugins" / "marketplace.json",
]


class ManifestTests(unittest.TestCase):
    def load(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def test_plugin_manifests(self):
        versions = set()
        for path in MANIFESTS:
            data = self.load(path)
            self.assertEqual(data["name"], "gentui")
            self.assertTrue(data["description"])
            self.assertEqual(data["license"], "MIT")
            self.assertIn("author", data)
            versions.add(data["version"])
        self.assertEqual(len(versions), 1)

    def test_codex_manifest_interface(self):
        data = self.load(PLUGIN_DIR / ".codex-plugin" / "plugin.json")
        interface = data["interface"]
        for field in (
            "displayName",
            "shortDescription",
            "longDescription",
            "developerName",
            "category",
            "capabilities",
        ):
            self.assertIn(field, interface)
        self.assertEqual(data["skills"], "./skills/")
        self.assertTrue((PLUGIN_DIR / "skills" / "gentui" / "SKILL.md").is_file())

    def test_marketplaces(self):
        for path in MARKETPLACES:
            data = self.load(path)
            self.assertEqual(data["name"], "gentui")
            self.assertTrue(data["plugins"])
            plugin = data["plugins"][0]
            self.assertEqual(plugin["name"], "gentui")
            source = plugin["source"]
            if isinstance(source, str):
                resolved = (ROOT / source).resolve()
            elif "path" in source:
                resolved = (ROOT / source["path"]).resolve()
            else:
                self.fail(f"unexpected source in {path}: {source}")
            self.assertEqual(resolved, PLUGIN_DIR.resolve())

    def test_skill_frontmatter_and_files(self):
        skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_text.startswith("---\n"))
        frontmatter = skill_text.split("---", 2)[1]
        self.assertIn("name: gentui", frontmatter)
        self.assertIn("description:", frontmatter)
        for relative in (
            "references/schema.md",
            "references/mermaid.md",
            "references/vendor.md",
            "scripts/gentui.py",
            "scripts/update_vendor.py",
        ):
            self.assertTrue((SKILL_DIR / relative).is_file(), relative)
        self.assertTrue((VENDOR_DIR / "VENDOR.json").is_file())

    def test_examples_present(self):
        expected = (
            "tour.json",
            "charts.json",
            "table.json",
            "mermaid-flow.mmd",
            "mermaid-sequence.mmd",
        )
        for name in expected:
            self.assertTrue((EXAMPLES_DIR / name).is_file(), name)

    def test_no_state_or_web_server_files(self):
        forbidden_names = {"state.json"}
        for path in ROOT.rglob("*"):
            if ".git" in path.parts:
                continue
            self.assertNotIn(path.name, forbidden_names, str(path))
        self.assertFalse((ROOT / "plugins" / "gentui" / "state.py").exists())
        for module in ("state.py", "forms.py"):
            self.assertFalse((SKILL_DIR / "scripts" / "gentui_lib" / module).exists())

    def test_ci_workflow(self):
        workflow = (ROOT / ".github" / "workflows" / "check.yml").read_text(encoding="utf-8")
        self.assertIn("unittest", workflow)
        self.assertIn("update_vendor.py --check", workflow)
        self.assertIn("3.10", workflow)


if __name__ == "__main__":
    unittest.main()
