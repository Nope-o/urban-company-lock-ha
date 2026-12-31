"""Tests for the installable custom integration layout."""

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]
INTEGRATION = ROOT / "custom_components" / "urbancompany"


class IntegrationLayoutTests(unittest.TestCase):
    """Keep files needed at runtime inside the integration directory."""

    def test_manifest_enables_the_user_config_flow(self):
        manifest = json.loads((INTEGRATION / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], "urbancompany")
        self.assertTrue(manifest["config_flow"])

    def test_custom_flow_translations_are_shipped(self):
        translations = json.loads(
            (INTEGRATION / "translations" / "en.json").read_text()
        )
        self.assertEqual(
            translations["config"]["step"]["user"]["data"]["session_id"],
            "Browser x-session-id",
        )
        self.assertEqual(
            set(translations["config"]["step"]["user"]["data"]),
            {"device_id", "session_id"},
        )
        self.assertIn("context", translations["config"]["step"])
        self.assertFalse((INTEGRATION / "strings.json").exists())

    def test_runtime_modules_do_not_import_repository_root_helpers(self):
        for module in INTEGRATION.glob("*.py"):
            source = module.read_text()
            self.assertNotIn("urban_company_web", source, module.name)


if __name__ == "__main__":
    unittest.main()
