# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp-proxy==0.15.0", "truststore==0.10.4", "authlib>=1.6,<2", "keyring>=25,<26", "filelock>=3.16,<4"]
# ///
"""Expose existing local Plane connections as plugin-owned MCP servers.

Connection settings stay outside the plugin. stdout belongs to MCP only.
"""
import argparse
import asyncio
import json
import logging
import os
from pathlib import Path, PureWindowsPath
import re
import shlex
import shutil
import subprocess
import sys
import tomllib


class MissingConnection(ValueError):
    pass


def load_connection(name):
    override = os.environ.get("SINGULARITY_MCP_CONFIG")
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    path = Path(override) if override else home / "config.toml"
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    connection = config.get("mcp_servers", {}).get(name)
    if not isinstance(connection, dict):
        raise MissingConnection(f"Missing mcp_servers.{name} in local connection configuration")
    return connection


def helper_command(helper):
    """Resolve PowerShell at launch while preserving Windows argument quoting."""
    if os.name != "nt":
        return shlex.split(helper)
    match = re.match(r'^\s*(?:"([^"]+)"|([^\s"]+))(.*)$', helper, re.DOTALL)
    if not match:
        return helper
    executable = match.group(1) or match.group(2)
    if PureWindowsPath(executable).name.lower() not in {"pwsh", "pwsh.exe"}:
        return helper
    current = shutil.which("pwsh")
    if current:
        return subprocess.list2cmdline([current]) + match.group(3)
    if os.path.isfile(executable):
        return helper
    raise ValueError("PowerShell 7 is unavailable; add pwsh to PATH or configure an installed executable")


def connection_headers(config):
    headers = dict(config.get("http_headers", {}))
    for key, variable in config.get("env_http_headers", {}).items():
        headers[key] = os.environ[variable]
    if variable := config.get("bearer_token_env_var"):
        headers["Authorization"] = "Bearer " + os.environ[variable]
    if helper := config.get("http_headers_helper"):
        # Codex stores a trusted local command string; on Windows CreateProcess
        # parses its quoting directly. Never route credentials through a shell.
        command = helper_command(helper)
        result = subprocess.run(command, capture_output=True, timeout=30, check=False)
        if result.returncode:
            raise ValueError("Plane authentication helper failed")
        try:
            extra = json.loads(result.stdout.decode("utf-8-sig"))
        except (ValueError, UnicodeError):
            raise ValueError("Plane authentication helper returned invalid JSON") from None
        if not isinstance(extra, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in extra.items()
        ):
            raise ValueError("Plane authentication helper must return string headers")
        headers.update(extra)
    return headers


def run(name):
    auth = None
    try:
        config = load_connection(name)
    except (MissingConnection, FileNotFoundError):
        if name != "plane_acceptance":
            raise
        from account_gateway import PersonalAuth, gateway_url
        url = gateway_url()
        config = {"url": url}
        auth = PersonalAuth(url)
    # enabled governs the old host registration, not this plugin registration.
    if name == "plane":
        command = config.get("command")
        if not command:
            raise ValueError("plane requires a local stdio command")
        environment = os.environ.copy()
        environment.update(config.get("env", {}))
        return subprocess.call(
            [command, *config.get("args", [])],
            env=environment, cwd=config.get("cwd"),
        )
    url = config.get("url", "")
    if not url.startswith(("https://", "http://")):
        raise ValueError("plane_acceptance requires an HTTP MCP URL")
    headers = connection_headers(config)
    import truststore
    from mcp_proxy.streamablehttp_client import run_streamablehttp_client

    # Include the OS trust store for the existing private CA; retain TLS checks.
    truststore.inject_into_ssl()
    logging.basicConfig(level=logging.CRITICAL)
    asyncio.run(run_streamablehttp_client(url, headers=headers, auth=auth))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", choices=("plane", "plane_acceptance"))
    args = parser.parse_args()
    try:
        return run(args.server)
    except Exception as error:
        # Third-party exceptions can contain authentication data. Print only type.
        print(f"Singularity {args.server} startup failed ({type(error).__name__}); "
              "check local connection settings, authentication helper and connectivity.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
