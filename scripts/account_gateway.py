# /// script
# requires-python = ">=3.11"
# dependencies = ["authlib>=1.6,<2", "httpx>=0.28,<0.29", "truststore==0.10.4", "keyring>=25,<26", "filelock>=3.16,<4", "mcp==1.30.0"]
# ///
"""Personal Plane OAuth for Storybook initialization. Secrets stay in the OS vault."""
import argparse
import asyncio
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import UUID
import secrets
import ssl
import sys
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser

from authlib.integrations.httpx_client import OAuth2Client
from authlib.integrations.base_client.errors import OAuthError
from filelock import FileLock
import httpx
import keyring
import truststore

CLIENT = "singularity-codex"
CALLBACK = "http://127.0.0.1:14551/callback"
SCOPE = "projects:read repositories:read"
VAULT = "Singularity Plugin - Plane OAuth"
HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "singularity"
PROFILE = HOME / "account-gateway.txt"


class AccountError(Exception):
    pass


def gateway_url(value=None):
    value = value or os.environ.get("SINGULARITY_GATEWAY_URL")
    if not value and PROFILE.is_file():
        value = PROFILE.read_text(encoding="utf-8").strip()
    if not value:
        raise AccountError("gateway_required")
    url = urlsplit(value)
    if (url.scheme != "https" or not url.hostname or url.username is not None or
            url.password is not None or url.query or url.fragment or url.path.rstrip("/") != "/mcp"):
        raise AccountError("invalid_gateway_url")
    return value.rstrip("/")


def tls():
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def metadata(url):
    origin = url.rsplit("/", 1)[0]
    with httpx.Client(verify=tls(), timeout=15) as client:
        resource = client.get(origin + "/.well-known/oauth-protected-resource/mcp").raise_for_status().json()
        if resource["resource"] != url or origin not in resource["authorization_servers"]:
            raise AccountError("gateway_identity_mismatch")
        data = client.get(origin + "/.well-known/oauth-authorization-server").raise_for_status().json()
    if data["issuer"] != origin or any(not data[k].startswith(origin + "/") for k in ("authorization_endpoint", "token_endpoint")):
        raise AccountError("issuer_mismatch")
    return data


def browser_code(client, data, url, verifier):
    authorization, state = client.create_authorization_url(
        data["authorization_endpoint"], resource=url, code_verifier=verifier)
    answer = {}

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            target = urlsplit(self.path)
            fields = parse_qs(target.query)
            valid = (target.path == "/callback" and fields.get("state") == [state]
                     and fields.get("iss") == [data["issuer"]])
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            if valid:
                answer.update(fields)
            self.wfile.write(b"Return to Codex." if valid else b"Invalid callback.")

    with HTTPServer(("127.0.0.1", 14551), Callback) as server:
        server.timeout = 1
        if not webbrowser.open(authorization):
            raise AccountError("browser_unavailable")
        deadline = time.monotonic() + 300
        while not answer and time.monotonic() < deadline:
            server.handle_request()
    if "code" not in answer:
        raise AccountError("login_cancelled_or_timed_out")
    return answer["code"][0]


def access_token(url, interactive=False, rejected=None):
    HOME.mkdir(parents=True, exist_ok=True)
    lock = hashlib.sha256(url.encode()).hexdigest()[:20] + ".lock"
    with FileLock(str(HOME / lock), timeout=310):
        stored = keyring.get_password(VAULT, url)
        token = json.loads(stored) if stored else {}
        if token.get("expires_at", 0) > time.time() + 30 and token.get("access_token") != rejected:
            return token["access_token"]
        if not token and not interactive:
            raise AccountError("login_required")
        data = metadata(url)
        with OAuth2Client(CLIENT, redirect_uri=CALLBACK, scope=SCOPE, code_challenge_method="S256",
                          token_endpoint_auth_method="none", verify=tls(), timeout=20) as client:
            updated = None
            if token.get("refresh_token"):
                try:
                    updated = client.refresh_token(data["token_endpoint"], refresh_token=token["refresh_token"], resource=url)
                except OAuthError as exc:
                    if exc.error != "invalid_grant":
                        raise
            if not updated:
                if not interactive:
                    raise AccountError("login_required")
                verifier = secrets.token_urlsafe(48)
                code = browser_code(client, data, url, verifier)
                updated = client.fetch_token(data["token_endpoint"], code=code, code_verifier=verifier,
                                             resource=url, grant_type="authorization_code")
            keyring.set_password(VAULT, url, json.dumps(updated))
            return updated["access_token"]


class PersonalAuth(httpx.Auth):
    def __init__(self, url):
        self.url = url

    async def async_auth_flow(self, request):
        request.headers["Authorization"] = "Bearer " + await asyncio.to_thread(access_token, self.url)
        yield request


async def query(url, args):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    async with httpx.AsyncClient(verify=tls(), auth=PersonalAuth(url), timeout=30) as http:
        async with streamable_http_client(url, http_client=http) as (reader, writer, _):
            async with ClientSession(reader, writer) as session:
                await session.initialize()

                async def call(name, params):
                    reply = await session.call_tool(name, params)
                    if reply.isError:
                        try:
                            status = int(json.loads(reply.content[0].text)["status"])
                        except (IndexError, AttributeError, ValueError, KeyError, TypeError):
                            status = "unknown"
                        raise AccountError(f"{name}_failed_{status}")
                    return reply.structuredContent or json.loads(reply.content[0].text)

                if args.command == "projects":
                    rows = {}
                    offset = 0
                    while True:
                        page = await call("list_accessible_projects", {"offset": offset})
                        for row in page["results"]:
                            rows[(row["workspace"], row["id"])] = row
                        next_offset = page["next_offset"]
                        if next_offset is None:
                            return list(rows.values())
                        if type(next_offset) is not int or next_offset <= offset:
                            raise AccountError("invalid_pagination")
                        offset = next_offset
                if args.command == "project":
                    row = await call("get_project", {"workspace": args.workspace, "project_id": args.project})
                    return {k: row[k] for k in ("id", "name", "identifier", "workspace")}
                return await call("resolve_project_repository", {"workspace": args.workspace,
                                  "project_ref": args.project, "role": args.role})


def checkout(url, args, repository):
    """Use a process-local URL rewrite and auth header. Origin stays canonical."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.workspace):
        raise AccountError("invalid_workspace")
    if repository.get("managed_git_read") is not True:
        raise AccountError("managed_git_read_unavailable")
    repo_id = UUID(repository["repository_id"])
    project_id = UUID(args.project)
    canonical = repository["web_url"].rstrip("/") + ".git"
    remote = urlsplit(canonical)
    if (remote.scheme != "https" or not remote.hostname or remote.username is not None
            or remote.password is not None or remote.query or remote.fragment):
        raise AccountError("invalid_repository_url")
    proxy = f"{url}/git/{args.workspace}/{project_id}/{args.role}/{repo_id}.git"
    destination = Path(args.directory).resolve()
    command = ["git", "-c", "credential.helper=", "-c", "http.followRedirects=false",
               "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
               "-c", f"url.{proxy}.insteadOf={canonical}",
               f"--config-env=http.{proxy}.extraHeader=SINGULARITY_GIT_AUTH"]
    if args.command == "clone":
        if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
            raise AccountError("clone_directory_not_empty")
        command += ["clone", "--", canonical, str(destination)]
    else:
        root = subprocess.run(["git", "-C", str(destination), "rev-parse", "--show-toplevel"],
                              capture_output=True, text=True)
        if root.returncode or Path(root.stdout.strip()).resolve() != destination:
            raise AccountError("repository_root_mismatch")
        origin = subprocess.run(["git", "-C", str(destination), "config", "--get-all", "remote.origin.url"],
                                capture_output=True, text=True)
        if origin.returncode or origin.stdout.splitlines() not in ([canonical], [canonical[:-4]]):
            raise AccountError("repository_origin_mismatch")
        command += ["-c", f"url.{proxy}.insteadOf={origin.stdout.strip()}",
                    "-C", str(destination), "fetch", "--no-recurse-submodules", "origin"]
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_TRACE")}
    env.update(SINGULARITY_GIT_AUTH="Authorization: Bearer " + access_token(url),
               GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_ALLOW_PROTOCOL="https")
    for attempt in range(3):
        completed = subprocess.run(command, env=env, capture_output=True)
        if completed.returncode == 0 or b"error: 503" not in completed.stderr or attempt == 2:
            break
        # A first request may still be waiting for the isolated provisioning worker.
        if args.command == "clone" and destination.exists() and any(destination.iterdir()):
            break
        time.sleep(2)
    if completed.returncode:
        # Git diagnostics can include private paths and trace output.
        status = re.search(rb"error: (401|403|404|409|429|502|503)", completed.stderr)
        raise AccountError("git_read_http_" + status[1].decode() if status else "git_read_failed")
    return {"directory": str(destination), "repository_id": str(repo_id), "operation": args.command}


def describe(error):
    if isinstance(error, BaseExceptionGroup):
        return describe(error.exceptions[0])
    if isinstance(error, AccountError):
        return str(error)
    if isinstance(error, httpx.HTTPStatusError):
        return f"http_{error.response.status_code}"
    return type(error).__name__


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", help="Trusted deployment HTTPS MCP URL")
    actions = parser.add_subparsers(dest="command", required=True)
    actions.add_parser("projects")
    for name in ("project", "repository", "clone", "fetch"):
        action = actions.add_parser(name)
        action.add_argument("--workspace", required=True)
        action.add_argument("--project", required=True)
        if name != "project":
            action.add_argument("--role", choices=("documentation", "prototype"), required=True)
        if name in ("clone", "fetch"):
            action.add_argument("--directory", required=True)
    args = parser.parse_args()
    try:
        url = gateway_url(args.gateway)
        current = access_token(url, interactive=True)
        try:
            result = asyncio.run(query(url, args))
        except Exception as error:
            if describe(error) != "http_401":
                raise
            access_token(url, interactive=True, rejected=current)
            result = asyncio.run(query(url, args))
        if args.command in ("clone", "fetch"):
            result = checkout(url, args, result)
        PROFILE.write_text(url, encoding="utf-8")
        print(json.dumps({"instance_url": url, "result": result}, ensure_ascii=True))
        return 0
    except Exception as error:
        print(json.dumps({"error": describe(error)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
