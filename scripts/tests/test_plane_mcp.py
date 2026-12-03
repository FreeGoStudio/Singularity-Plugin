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
    def test_windows_powershell_is_resolved_on_each_launch(self):
        suffix = ' -NoProfile -File "D:/scripts with spaces/headers.ps1" -Value "a\\b $x; c"'
        for executable in ['pwsh', 'pwsh.exe', '"C:/old Codex/runtime/pwsh.EXE"']:
            with self.subTest(executable=executable), patch.object(launcher.os, "name", "nt"), \
                 patch.object(launcher.shutil, "which", side_effect=['C:/runtime one/pwsh.exe', 'C:/runtime two/pwsh.exe']):
                self.assertEqual(launcher.helper_command(executable + suffix), '"C:/runtime one/pwsh.exe"' + suffix)
                self.assertEqual(launcher.helper_command(executable + suffix), '"C:/runtime two/pwsh.exe"' + suffix)

    def test_windows_existing_explicit_path_works_without_path_entry(self):
        helper = '"C:/PowerShell 7/pwsh.exe" -File "D:/headers.ps1"'
        with patch.object(launcher.os, "name", "nt"), \
             patch.object(launcher.shutil, "which", return_value=None), \
             patch.object(launcher.os.path, "isfile", return_value=True):
            self.assertEqual(launcher.helper_command(helper), helper)

    def test_missing_powershell_fails_without_exposing_helper_arguments(self):
        with patch.object(launcher.os, "name", "nt"), \
             patch.object(launcher.shutil, "which", return_value=None), \
             patch.object(launcher.os.path, "isfile", return_value=False), \
             patch.object(launcher.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "PowerShell 7 is unavailable") as error:
                launcher.connection_headers({"http_headers_helper": '"C:/removed/pwsh.exe" -Value private-value'})
            self.assertNotIn("private-value", str(error.exception))
            run.assert_not_called()

    def test_other_helpers_and_posix_quoting_are_preserved(self):
        helper = '"C:/custom helper/tool.exe" --value "a b"'
        with patch.object(launcher.os, "name", "nt"), patch.object(launcher.shutil, "which") as which:
            self.assertEqual(launcher.helper_command(helper), helper)
            which.assert_not_called()
        with patch.object(launcher.os, "name", "posix"):
            self.assertEqual(launcher.helper_command('/usr/bin/pwsh -File "a b.ps1"'),
                             ['/usr/bin/pwsh', '-File', 'a b.ps1'])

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
        config = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
        self.assertTrue({"singularity_plane", "singularity_plane_acceptance"}.issubset(config["mcpServers"]))
        for name in ("singularity_plane", "singularity_plane_acceptance"):
            server = config["mcpServers"][name]
            self.assertEqual(server["args"][-1], name.removeprefix("singularity_"))
            self.assertTrue((ROOT / server["args"][-2]).is_file())
            self.assertEqual(server["env"], {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
            self.assertNotIn("url", server)


if __name__ == "__main__":
    unittest.main()
