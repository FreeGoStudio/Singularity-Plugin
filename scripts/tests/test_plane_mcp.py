import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("plane_mcp", ROOT / "scripts/plane_mcp.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class PlaneMcpTests(unittest.TestCase):
    def test_disabled_host_config_still_launches_plugin_with_private_environment(self):
        config = {"command": "uvx", "args": ["plane-mcp-server", "stdio"],
                  "enabled": False, "env": {"PLANE_API_KEY": "test-secret"}}
        with patch.object(launcher, "load_connection", return_value=config), \
             patch.object(launcher.subprocess, "call", return_value=0) as call:
            self.assertEqual(launcher.run("plane"), 0)
        self.assertEqual(call.call_args.args[0], ["uvx", "plane-mcp-server", "stdio"])
        self.assertEqual(call.call_args.kwargs["env"]["PLANE_API_KEY"], "test-secret")
        self.assertNotIn("test-secret", str(call.call_args.args))

    def test_explicit_external_config_and_missing_connection(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "connections.toml"
            path.write_text('[mcp_servers.plane]\ncommand="uvx"\n', encoding="utf-8")
            with patch.dict(os.environ, {"SINGULARITY_MCP_CONFIG": str(path)}):
                self.assertEqual(launcher.load_connection("plane")["command"], "uvx")
                with self.assertRaises(ValueError):
                    launcher.load_connection("plane_acceptance")

    def test_helper_headers_remain_in_memory(self):
        result = subprocess.CompletedProcess([], 0, b'{"Authorization":"Bearer private"}', b'')
        with patch.object(launcher.subprocess, "run", return_value=result) as run:
            headers = launcher.connection_headers({"http_headers_helper": "helper", "http_headers": {"X-Test": "yes"}})
        self.assertEqual(headers, {"Authorization": "Bearer private", "X-Test": "yes"})
        self.assertNotIn("private", str(run.call_args))
        self.assertFalse(run.call_args.kwargs.get("shell", False))

    def test_helper_failure_does_not_disclose_output(self):
        for result in [subprocess.CompletedProcess([], 1, b'secret', b'secret'),
                       subprocess.CompletedProcess([], 0, b'secret', b''),
                       subprocess.CompletedProcess([], 0, b'[]', b'')]:
            with self.subTest(result=result.returncode), \
                 patch.object(launcher.subprocess, "run", return_value=result):
                with self.assertRaises(ValueError) as error:
                    launcher.connection_headers({"http_headers_helper": "helper"})
                self.assertNotIn("secret", str(error.exception))

    def test_both_servers_are_packaged_without_machine_configuration(self):
        manifest = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        config = json.loads((ROOT / manifest["mcpServers"]).read_text(encoding="utf-8"))
        self.assertTrue({"singularity_plane", "singularity_plane_acceptance"}.issubset(config["mcpServers"]))
        for name in ("singularity_plane", "singularity_plane_acceptance"):
            server = config["mcpServers"][name]
            self.assertEqual(server["args"][-1], name.removeprefix("singularity_"))
            self.assertTrue((ROOT / server["args"][-2]).is_file())
            self.assertEqual(server["env"], {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
            self.assertNotIn("url", server)


if __name__ == "__main__":
    unittest.main()
