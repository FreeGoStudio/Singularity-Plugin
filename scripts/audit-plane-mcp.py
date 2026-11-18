# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.26.0"]
# ///
"""Capture public MCP tool contracts without business data or connection secrets."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def capture(root):
    manifest = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))
    inventory = {"schema_version": 1, "servers": {}}
    for name, server in manifest["mcpServers"].items():
        params = StdioServerParameters(
            command=server["command"], args=server["args"], cwd=str(root),
            env={**os.environ, **server.get("env", {})},
        )
        async with stdio_client(params) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                tools = []
                cursor = None
                seen = set()
                while True:
                    page = await session.list_tools(cursor=cursor)
                    for tool in page.tools:
                        tools.append({"name": tool.name, "inputSchema": tool.inputSchema,
                                      "outputSchema": tool.outputSchema,
                                      "annotations": tool.annotations.model_dump(exclude_none=True)
                                      if tool.annotations else None})
                    cursor = page.nextCursor
                    if not cursor:
                        break
                    if cursor in seen:
                        raise ValueError("Repeated tools/list cursor")
                    seen.add(cursor)
                tools.sort(key=lambda tool: tool["name"])
                canonical = json.dumps(tools, sort_keys=True, ensure_ascii=False).encode("utf-8")
                inventory["servers"][name] = {
                    "tool_count": len(tools), "contract_sha256": hashlib.sha256(canonical).hexdigest(),
                    "tools": tools,
                }
    return inventory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inventory = asyncio.run(asyncio.wait_for(capture(args.plugin_root.resolve()), timeout=180))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({name: entry["tool_count"] for name, entry in inventory["servers"].items()}))
