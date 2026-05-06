import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PokeMetadataTests(unittest.TestCase):
    def test_integration_json_has_exact_kitchen_fields(self):
        data = json.loads((ROOT / "poke" / "integration.json").read_text())

        self.assertEqual(
            set(data.keys()),
            {"name", "serverUrl", "shortDescription", "description"},
        )
        self.assertEqual(data["name"], "Avasara")
        self.assertEqual(data["serverUrl"], "https://mcp.useavasara.com/mcp")

    def test_recipe_json_has_flagship_recipe_fields(self):
        data = json.loads((ROOT / "poke" / "recipes" / "opportunity-scout-by-avasara.json").read_text())

        self.assertEqual(
            set(data.keys()),
            {"name", "description", "context", "prefilledFirstText"},
        )
        self.assertEqual(data["name"], "Avasara Opportunity Scout")
        self.assertIsInstance(data["context"], list)
        self.assertGreaterEqual(len(data["context"]), 5)


if __name__ == "__main__":
    unittest.main()
