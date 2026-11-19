import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prototype_mcp", ROOT / "scripts/prototype_mcp.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PrototypeMcpTests(unittest.TestCase):
    def test_explicit_projects_preserved_and_reload_without_restart(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SINGULARITY_PROTOTYPE_CONFIG": str(Path(tmp) / "projects.json")}):
            self.assertEqual(module.load_projects(), {})
            module.register("alpha", "http://localhost:6006/mcp", "http://localhost:6007/mcp")
            module.register("beta", "http://localhost:7006/mcp", "http://localhost:7007/mcp")
            module.register("alpha", "http://localhost:8006/mcp", "http://localhost:8007/mcp")
            self.assertEqual(set(module.load_projects()), {"alpha", "beta"})
            self.assertEqual(module.load_projects()["beta"]["inspection"], "http://localhost:7007/mcp")
            self.assertEqual(module.load_projects()["alpha"]["storybook"], "http://localhost:8006/mcp")

    def test_no_embedded_secrets_or_non_http_urls(self):
        for url in ["file:///tmp/server", "http://user:secret@localhost/mcp", "http://localhost/mcp?token=secret", "http://localhost/mcp#token", "http://"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                module.validate_url(url)

    def test_plugin_contains_project_neutral_entry(self):
        config = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
        entry = config["mcpServers"]["singularity_prototype"]
        self.assertEqual(entry["args"][-1], "scripts/prototype_mcp.py")
        self.assertIn("SINGULARITY_PROTOTYPE_CONFIG", entry["env_vars"])
        self.assertNotIn("6117", json.dumps(entry))
        self.assertNotIn("KIOSK", json.dumps(entry))
        self.assertNotIn("test-run", module.STORYBOOK_READ_TOOLS)


if __name__ == "__main__":
    unittest.main()
