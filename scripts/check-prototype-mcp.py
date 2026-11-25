# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Read-only verification through the plugin's actual stdio entry, not direct HTTP."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(args):
    root = Path(args.plugin_root).resolve()
    params = StdioServerParameters(command=sys.executable, args=[str(root / "scripts/prototype_mcp.py")], cwd=str(root))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            assert len(tools) == 7
            assert any(tool.name == 'prototype_documentation' for tool in tools)
            async def call(name, **kwargs):
                result = await session.call_tool(name, kwargs)
                assert not result.isError, result
                if result.structuredContent is not None:
                    return result.structuredContent
                try:
                    return json.loads(result.content[0].text)
                except (ValueError, IndexError):
                    return result.content
            projects = await call("prototype_list_projects")
            assert any(p["project"] == args.project for p in projects["projects"])
            pages = await call("prototype_list_pages", project=args.project)
            assert any(p["id"] == args.page for p in pages["pages"])
            data = await call("prototype_inspect", project=args.project, page_id=args.page)
            assert data["current"]["source"] == "declared_initial_state"
            assert data["components"] and data["page"]["actions"]
            listing = await call("storybook_list_tools", project=args.project)
            assert any(t["name"] == "stories-preview" for t in listing["tools"])
            await call("storybook_call", project=args.project, tool="get-storybook-story-instructions", arguments={})
            # Invalid sessions must stay errors across the wrapper.
            bad = await session.call_tool("prototype_inspect", {"project": args.project, "page_id": args.page, "session_id": "missing-verification-session"})
            assert bad.isError
            bad = await session.call_tool("prototype_list_pages", {"project": "missing-verification-project"})
            assert bad.isError
            if args.session_a and args.session_b:
                snapshots = []
                for sid in (args.session_a, args.session_b):
                    value = await call("prototype_inspect", project=args.project, page_id=args.page, session_id=sid)
                    assert value["current"]["source"] == "browser_session"
                    assert value["current"]["sessionId"] == sid
                    assert value["current"]["capturedAt"] and value["current"]["ageMs"] >= 0
                    snapshots.append(value)
                assert snapshots[0]["current"]["snapshot"]["state"] != snapshots[1]["current"]["snapshot"]["state"]
            print(json.dumps({"passed": True, "project": args.project, "tools": [t.name for t in tools], "storybookTools": [t["name"] for t in listing["tools"]], "browserSessionsVerified": bool(args.session_a and args.session_b)}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--project", required=True)
    parser.add_argument("--page", required=True)
    parser.add_argument("--session-a")
    parser.add_argument("--session-b")
    asyncio.run(check(parser.parse_args()))
