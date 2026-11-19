# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.26.0"]
# ///
"""Read-only smoke check of the packaged MCP launch commands (no business writes)."""
import argparse
import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(root):
    config = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))
    failures = []
    for name, server in config["mcpServers"].items():
        if name not in {"singularity_plane", "singularity_plane_acceptance"}:
            continue
        params = StdioServerParameters(
            command=server["command"], args=server["args"],
            cwd=str(root), env={**os.environ, **server.get("env", {})},
        )
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                names = []
                cursor = None
                while True:
                    result = await session.list_tools(cursor=cursor)
                    names.extend(tool.name for tool in result.tools)
                    cursor = result.nextCursor
                    if not cursor:
                        break
                assert names, f"{name}: no tools returned"
                print(json.dumps({"server": name, "tool_count": len(names), "tools": names}))
                if server["args"][-1] == "plane_acceptance":
                    result = await session.call_tool("get_current_user", {})
                    probe = "get_current_user"
                else:
                    result = await session.call_tool("project", {"action": "list", "per_page": 1})
                    probe = "project list"
                if result.isError:
                    failures.append(name)
                print(f"{name}: {probe} {'FAILED' if result.isError else 'passed'} (response withheld)")
    return 1 if failures else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    raise SystemExit(asyncio.run(asyncio.wait_for(check(args.plugin_root.resolve()), timeout=180)))
