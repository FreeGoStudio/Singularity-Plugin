# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.26.0"]
# ///
"""Exercise module assignment with disposable fixtures, then remove only those fixtures."""
import argparse
import asyncio
from contextlib import AsyncExitStack
import importlib.util
import json
import os
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("parity", ROOT / "scripts/check-plane-parity.py")
parity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parity)


async def check(workspace, project_name):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    manifest = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
    report = {"checks": [], "fixtures_cleaned": False}
    async with AsyncExitStack() as stack:
        log = stack.enter_context(open(os.devnull, "w"))
        sessions = {}
        for server in manifest["mcpServers"].values():
            if server["args"][-1] != "plane_acceptance":
                continue
            streams = await stack.enter_async_context(stdio_client(StdioServerParameters(
                command=server["command"], args=server["args"], cwd=str(ROOT),
                env={**os.environ, **server.get("env", {})},
            ), errlog=log))
            session = await stack.enter_async_context(ClientSession(*streams))
            await session.initialize()
            sessions[server["args"][-1]] = session
        gateway = sessions["plane_acceptance"]

        async def call(session, name, args):
            return parity.payload(await session.call_tool(name, args))

        tools = {tool.name for tool in (await gateway.list_tools()).tools}
        assert {"create_module", "update_module", "delete_module", "list_project_modules", "list_module_work_items", "assign_module_work_items",
                "remove_module_work_item"} <= tools
        report["checks"].append("tools_discovered")
        projects = parity.records(await call(gateway, "list_accessible_projects", {"workspace": workspace}))
        matches = [p for p in projects if p["name"] == project_name and p["workspace"] == workspace]
        assert len(matches) == 1, "Project not uniquely visible on first page"
        base = {"workspace": workspace, "project_id": matches[0]["id"]}
        marker = "MCP module acceptance " + str(uuid4())
        module_id = item_id = None
        try:
            module = await call(gateway, "create_module", {**base, "fields": {
                "name": marker, "description": "Disposable MCP creation acceptance module",
                "status": "planned",
            }})
            module_id = module["id"]
            assert module["name"] == marker and module["status"] == "planned"
            report["checks"].append("module_created_via_gateway")
            updated = await call(gateway, "update_module", {**base, "module_id": module_id,
                "fields": {"name": marker + " updated", "description": "Edited by MCP", "target_date": None}})
            assert updated["name"] == marker + " updated" and updated["description"] == "Edited by MCP"
            assert updated["status"] == "planned" and updated["target_date"] is None
            item = await call(gateway, "create_work_item", {**base, "fields": {"name": marker}, "idempotency_key": marker})
            item_id = item["id"]
            selected = {**base, "module_id": module_id}
            # Query enough records for this newly created fixture; fail rather than guess if absent.
            modules = parity.records(await call(gateway, "list_project_modules", {**base, "query": {"per_page": 100}}))
            assert any(m["id"] == module_id for m in modules)
            assert next(m for m in modules if m["id"] == module_id)["name"] == marker + " updated"
            report["checks"].append("module_updated_and_read_back")
            await call(gateway, "assign_module_work_items", {**selected, "item_ids": [item_id]})
            members = parity.records(await call(gateway, "list_module_work_items", selected))
            assert any(i["id"] == item_id for i in members)
            report["checks"].append("assigned_and_read_back")
            await call(gateway, "remove_module_work_item", {**selected, "item_id": item_id})
            members = parity.records(await call(gateway, "list_module_work_items", selected))
            assert not any(i["id"] == item_id for i in members)
            preserved = await call(gateway, "get_work_item", {
                "workspace": workspace, "project_ref": base["project_id"], "item_id": item_id,
            })
            assert preserved["id"] == item_id
            report["checks"].append("removed_and_work_item_preserved")
            # Delete a module with an active association and verify the work item survives.
            await call(gateway, "assign_module_work_items", {**selected, "item_ids": [item_id]})
            await call(gateway, "delete_module", selected)
            modules = parity.records(await call(gateway, "list_project_modules", {**base, "query": {"per_page": 100}}))
            assert not any(m["id"] == module_id for m in modules)
            module_id = None
            preserved = await call(gateway, "get_work_item", {
                "workspace": workspace, "project_ref": base["project_id"], "item_id": item_id,
            })
            assert preserved["id"] == item_id
            report["checks"].append("module_deleted_and_work_item_preserved")
        finally:
            try:
                if item_id:
                    await call(gateway, "delete_work_item", {**base, "item_id": item_id, "idempotency_key": marker + " cleanup"})
            finally:
                if module_id:
                    await call(gateway, "delete_module", {**base, "module_id": module_id})
            report["fixtures_cleaned"] = True
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = asyncio.run(check(args.workspace, args.project_name))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
