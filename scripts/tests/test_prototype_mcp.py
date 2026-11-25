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
    def test_documentation_exact_version_digest_and_requirement_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SINGULARITY_PROTOTYPE_CONFIG": str(Path(tmp) / 'projects.json')}):
            module.register('alpha','http://localhost:6006/mcp','http://localhost:6007/mcp')
            index = {'schemaVersion': 1, 'version': {'projectId':'uuid-a','sourceCommit':'a'*40,'dirty':True}, 'pages':[{'id':'home'}],
                     'requirements':[{'id':'A'},{'id':'B'}], 'annotations':[
                         {'key':'A/1','requirementId':'A','pageId':'home','status':'active','lifetime':'requirement'},
                         {'key':'B/1','requirementId':'B','pageId':'home','status':'active','lifetime':'persistent'}]}
            path = Path(tmp)/'index.json'; path.write_text(json.dumps(index),encoding='utf-8')
            module.register_documentation('alpha',path)
            self.assertEqual([n['key'] for n in module.read_documentation('alpha','a'*40,'A')['annotations']],['A/1'])
            self.assertEqual([n['key'] for n in module.read_documentation('alpha','a'*40)['annotations']],['B/1'])
            self.assertTrue(module.read_documentation('alpha','a'*40)['version']['dirty'])
            for commit, req, page in [('b'*40,'A',None),('a'*40,'C',None),('a'*40,'A','missing')]:
                with self.assertRaises(ValueError): module.read_documentation('alpha',commit,req,page)
            module.register('alpha','http://localhost:6008/mcp','http://localhost:6009/mcp')
            module.read_documentation('alpha','a'*40,'A')
            path.write_text(json.dumps({**index,'pages':[]}),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'changed'): module.read_documentation('alpha','a'*40,'A')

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
