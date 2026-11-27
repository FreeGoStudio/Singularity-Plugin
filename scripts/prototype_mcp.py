# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Plugin-owned, project-explicit access to Storybook and prototype inspection MCPs."""
import argparse
import asyncio
import json
import hashlib
import os
from pathlib import Path
import re
import sys
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

STORYBOOK_READ_TOOLS = {
    "get-storybook-story-instructions", "stories-find-by-component",
    "stories-preview", "stories-changed", "docs-list", "docs-show", "docs-show-story",
}


def canvas_url(manager_url):
    parts = urlsplit(manager_url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    route = dict(query).get("path", "")
    if parts.scheme not in {"http", "https"} or not route.startswith("/story/"):
        return manager_url
    story = route.removeprefix("/story/")
    if not story or "/" in story:
        return manager_url
    canvas = urlsplit(urljoin(manager_url, "iframe.html"))
    params = [("id", story), ("viewMode", "story")]
    params.extend((k, v) for k, v in query if k in {"args", "globals"})
    return urlunsplit(canvas._replace(query=urlencode(params), fragment=""))


def use_canvas_previews(result):
    if result.isError or not isinstance(result.structuredContent, dict):
        return result
    replacements = {}
    for story in result.structuredContent.get("stories", []):
        url = story.get("previewUrl")
        if isinstance(url, str):
            replacements[url] = canvas_url(url)
            story["previewUrl"] = replacements[url]
    for item in result.content:
        if item.type == "text":
            for source in sorted(replacements, key=len, reverse=True):
                item.text = item.text.replace(source, replacements[source])
    return result


def config_path():
    return Path(os.environ.get("SINGULARITY_PROTOTYPE_CONFIG") or
                Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "singularity-prototypes.json")


def validate_url(value):
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Expected HTTP MCP URL without embedded credentials, query or fragment")
    return value


def load_projects():
    path = config_path()
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("projects"), dict):
        raise ValueError("Invalid prototype connection registry")
    for entry in data["projects"].values():
        for key in ("storybook", "inspection"):
            if entry.get(key):
                validate_url(entry[key])
    return data["projects"]


def register(project, storybook, inspection):
    if not re.fullmatch(r"[\w.-]{1,100}", project):
        raise ValueError("Use a stable project key without spaces or paths")
    projects = load_projects()
    projects[project] = {**projects.get(project, {}), "storybook": validate_url(storybook), "inspection": validate_url(inspection)}
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"version": 1, "projects": projects}, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    temporary.replace(path)


def register_documentation(project, index_path):
    projects = load_projects()
    if project not in projects:
        raise ValueError('Register and verify the project before its documentation index')
    path = Path(index_path).resolve(strict=True)
    content = path.read_bytes()
    value = json.loads(content)
    if value.get('schemaVersion') != 1 or not re.fullmatch(r'[0-9a-f]{40,64}', value.get('version', {}).get('sourceCommit', '')):
        raise ValueError('Index must declare a full source commit and supported schema')
    if not value['version'].get('projectId'):
        raise ValueError('Index project identity is required')
    projects[project]['documentation'] = {'path': str(path), 'sha256': hashlib.sha256(content).hexdigest(), 'projectId': value['version']['projectId']}
    config = config_path()
    temporary = config.with_suffix('.tmp')
    temporary.write_text(json.dumps({'version': 1, 'projects': projects}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    temporary.replace(config)


def read_documentation(project, source_commit, requirement_id=None, page_id=None):
    entry = load_projects().get(project, {}).get('documentation')
    if not entry:
        raise ValueError('No explicit documentation index registered for this project')
    content = Path(entry['path']).read_bytes()
    if hashlib.sha256(content).hexdigest() != entry['sha256']:
        raise ValueError('Registered index changed; explicitly register the intended build again')
    value = json.loads(content)
    if value['version']['sourceCommit'] != source_commit or value['version']['projectId'] != entry['projectId']:
        raise ValueError('Requested version or project does not match the registered index')
    if requirement_id is not None and not any(r['id'] == requirement_id for r in value['requirements']):
        raise ValueError('Requirement not present in this fixed index')
    pages = [p for p in value['pages'] if page_id is None or p['id'] == page_id]
    if page_id is not None and not pages:
        raise ValueError('Page not present in this fixed index')
    page_ids = {p['id'] for p in pages}
    value['pages'] = pages
    value['annotations'] = [n for n in value['annotations'] if n['pageId'] in page_ids and n['status'] != 'retired' and
                            ((n['requirementId'] == requirement_id or requirement_id in n.get('related_requirements', [])) if requirement_id is not None else n['lifetime'] == 'persistent')]
    relevant = {n['requirementId'] for n in value['annotations']} | ({requirement_id} if requirement_id else set())
    value['requirements'] = [r for r in value['requirements'] if r['id'] in relevant]
    value['diagnostics'] = [d for d in value.get('diagnostics', []) if requirement_id is None or d.get('requirementId') == requirement_id]
    return value


async def upstream(project, service, operation, **kwargs):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    entry = load_projects().get(project)
    if entry is None:
        raise ValueError("Unknown project; call prototype_list_projects first")
    url = entry.get(service)
    if not url:
        raise ValueError(f"No {service} MCP configured for this project")
    try:
        async with asyncio.timeout(60):
            async with streamablehttp_client(url, timeout=10, sse_read_timeout=45) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    if operation == "list_tools":
                        tools, cursor = [], None
                        while True:
                            result = await session.list_tools(cursor=cursor)
                            tools.extend(result.tools)
                            cursor = result.nextCursor
                            if not cursor:
                                return tools
                    return await session.call_tool(kwargs["name"], kwargs.get("arguments", {}))
    except Exception as error:
        # Do not expose arbitrary transport exceptions or local credentials.
        raise RuntimeError(f"{service} MCP request failed ({type(error).__name__}); check project configuration and running preview service") from None


def create_server():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import CallToolResult, ToolAnnotations
    server = FastMCP("singularity-prototype", log_level="CRITICAL", instructions="First call prototype_list_projects and select the intended registered project. Every call requires that project; never infer it from another chat. Use storybook_list_tools for actual upstream schemas. prototype_inspect without session_id is INITIAL state only. For current browser state, list sessions and identify the intended window, then inspect its explicit session_id; inspect freshness and never substitute another session. These are read-only tools, not UI automation or final business acceptance.")
    readonly = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True)

    @server.tool(annotations=readonly)
    def prototype_documentation(project: str, source_commit: str, requirement_id: str | None = None, page_id: str | None = None) -> dict:
        """Read explicitly registered, digest-checked documentation without a browser. Requires exact source commit. No requirement means persistent notes only. Draft metadata is preserved; never indicates approval."""
        return read_documentation(project, source_commit, requirement_id, page_id)

    @server.tool(annotations=readonly)
    def prototype_list_projects() -> dict:
        """List registered project keys and endpoints; registration does not imply services are running."""
        return {"projects": [{"project": key, **entry} for key, entry in load_projects().items()]}

    @server.tool(annotations=readonly)
    async def prototype_list_pages(project: str) -> CallToolResult:
        """Discover page IDs and routes from the project's running inspection MCP."""
        return await upstream(project, "inspection", "call_tool", name="prototype-list-pages")

    @server.tool(annotations=readonly)
    async def prototype_list_sessions(project: str, page_id: str) -> CallToolResult:
        """List browser snapshots; closed windows may remain until expiry. Do not automatically choose the newest window."""
        return await upstream(project, "inspection", "call_tool", name="prototype-list-sessions", arguments={"pageId": page_id})

    @server.tool(annotations=readonly)
    async def prototype_inspect(project: str, page_id: str, session_id: str | None = None) -> CallToolResult:
        """Read structure, component contracts, interactions/scenarios and state. No session_id means initial state. Explicit session_id reads that window's last snapshot including controls, Views and freshness. Expired sessions fail; does not operate UI."""
        arguments = {"pageId": page_id}
        if session_id is not None:
            if not session_id:
                raise ValueError("session_id cannot be empty")
            arguments["sessionId"] = session_id
        return await upstream(project, "inspection", "call_tool", name="prototype-inspect", arguments=arguments)

    @server.tool(annotations=readonly)
    async def storybook_list_tools(project: str) -> dict:
        """Read actual official Storybook tool schemas; only the listed read tools are forwarded. Framework-dependent documentation tools may be absent."""
        tools = await upstream(project, "storybook", "list_tools")
        return {"tools": [t.model_dump(mode="json", exclude_none=True) for t in tools if t.name in STORYBOOK_READ_TOOLS], "otherTools": [t.name for t in tools if t.name not in STORYBOOK_READ_TOOLS]}

    @server.tool(annotations=readonly)
    async def storybook_call(project: str, tool: str, arguments: dict, review_panel: bool = False) -> CallToolResult:
        """Call an actual Storybook read tool using its discovered schema (instructions, component lookup, preview links, changed stories or docs). Story previews open the canvas by default; set review_panel for the original Storybook Manager link. Does not forward mutation or test tools."""
        if tool not in STORYBOOK_READ_TOOLS:
            raise ValueError("Not a supported Storybook read tool; call storybook_list_tools")
        tools = await upstream(project, "storybook", "list_tools")
        if tool not in {t.name for t in tools}:
            raise ValueError("Tool unavailable on this Storybook server")
        result = await upstream(project, "storybook", "call_tool", name=tool, arguments=arguments)
        return use_canvas_previews(result) if tool == "stories-preview" and not review_panel else result

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action")
    registration = sub.add_parser("register")
    registration.add_argument("--project", required=True)
    registration.add_argument("--storybook-url", required=True)
    registration.add_argument("--inspection-url", required=True)
    documentation = sub.add_parser('register-documentation')
    documentation.add_argument('--project', required=True)
    documentation.add_argument('--index', required=True)
    args = parser.parse_args()
    if args.action == "register":
        register(args.project, args.storybook_url, args.inspection_url)
        print(f"Registered prototype project: {args.project}")
    elif args.action == 'register-documentation':
        register_documentation(args.project, args.index)
        print(f'Registered documentation for: {args.project}')
    else:
        create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
