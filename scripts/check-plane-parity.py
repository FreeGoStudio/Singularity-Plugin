# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.26.0"]
# ///
"""Compare read-only Plane/Gateway samples; never save identities or business data."""
import argparse
import asyncio
from contextlib import AsyncExitStack
import json
import os
from pathlib import Path

def payload(result):
    if result.isError:
        message = " ".join(c.text for c in result.content if c.type == "text").lower()
        category = next((code for needle, code in [
            ("validation error", "response_validation_error"),
            ("403", "permission_denied"), ("404", "not_found"),
            ("401", "unauthorized"), ("unexpected keyword", "client_argument_error"),
        ] if needle in message), "tool_returned_error")
        raise ValueError(category)
    value = result.structuredContent
    if value is None:
        for block in result.content:
            if block.type == "text":
                try:
                    value = json.loads(block.text)
                    break
                except ValueError:
                    continue
    if isinstance(value, dict) and set(value) == {"result"}:
        value = value["result"]
    if not isinstance(value, (dict, list)):
        raise ValueError("unexpected_response_shape")
    return value


def records(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and isinstance(value.get("results"), list):
        return value["results"]
    raise ValueError("unexpected_collection_shape")


def compare_values(left, right):
    """Report field names/counts only, retaining no response values."""
    if isinstance(left, dict) and isinstance(right, dict) and "id" in left and "id" in right:
        shared = set(left) & set(right)
        return {
            "same_id": left["id"] == right["id"],
            "same_fields": set(left) == set(right),
            "different_shared_fields": sorted(k for k in shared if left[k] != right[k]),
            "legacy_only_fields": sorted(set(left) - set(right)),
            "gateway_only_fields": sorted(set(right) - set(left)),
        }
    a, b = records(left), records(right)
    # Some member responses use member.id, not the collection row's id.
    def ids(items):
        values = []
        for item in items:
            if not isinstance(item, dict) or "id" not in item:
                return None
            values.append(item["id"])
        return set(values)
    ai, bi = ids(a), ids(b)
    return {
        "legacy_sample_count": len(a), "gateway_sample_count": len(b),
        "same_sample_ids": ai == bi if ai is not None and bi is not None else None,
        "exact_sample_equal": a == b,
        "pagination_equivalent": False,
    }


async def check(root, workspace, project_name=None):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    manifest = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))
    report = {"scope": "single_user_read_samples_only", "workspace": workspace,
              "business_writes": False, "full_parity_verified": False, "checks": []}
    async with AsyncExitStack() as stack:
        log = stack.enter_context(open(os.devnull, "w"))
        sessions = {}
        for server in manifest["mcpServers"].values():
            streams = await stack.enter_async_context(stdio_client(StdioServerParameters(
                command=server["command"], args=server["args"], cwd=str(root),
                env={**os.environ, **server.get("env", {})},
            ), errlog=log))
            session = await stack.enter_async_context(ClientSession(*streams))
            await session.initialize()
            sessions[server["args"][-1]] = session
        legacy, gateway = sessions["plane"], sessions["plane_acceptance"]

        async def call(session, name, args):
            return payload(await session.call_tool(name, args))

        left = await call(legacy, "member", {"action": "me"})
        right = await call(gateway, "get_current_user", {})
        report["same_user"] = bool(left.get("id")) and left.get("id") == right.get("id")
        report["checks"].append({"operation": "member.me", **compare_values(left, right)})
        if not report["same_user"]:
            return report
        projects = await call(gateway, "list_accessible_projects", {"workspace": workspace, "offset": 0})
        available = records(projects)
        if project_name:
            available = [project for project in available if project.get("name") == project_name]
            if len(available) != 1:
                raise ValueError("project_name_missing_or_ambiguous_on_first_page")
        report["project_selection"] = "explicit_name" if project_name else "first_visible"
        if not available:
            report["no_accessible_project"] = True
            return report
        project = available[0]
        project_id = project["id"]
        # Never substitute an unrequested workspace returned by a remote server.
        if project.get("workspace") != workspace:
            raise ValueError("unexpected_project_workspace")
        native = {"workspace": workspace, "project_id": project_id}
        probes = [
            ("project.list", "project", {"action": "list", "per_page": 100},
             "list_accessible_projects", {"workspace": workspace, "offset": 0}),
            ("project.retrieve", "project", {"action": "retrieve", "project_id": project_id},
             "get_project", native),
        ]
        for tool, action, kind in [("state", "list", "states"), ("label", "list", "labels"),
                                   ("member", "list_project", "members")]:
            old_args = {"action": action, "project_id": project_id}
            if tool != "member":
                old_args["per_page"] = 100
            probes.append((f"{tool}.{action}", tool, old_args,
                           "get_project_metadata", {**native, "kind": kind, "query": {"per_page": 100}}))
        probes.append(("workitem.list", "workitem", {"action": "list", "project_id": project_id, "per_page": 10},
                       "list_work_items", {**native, "query": {"per_page": 10}}))
        for operation, old_tool, old_args, new_tool, new_args in probes:
            result = {"operation": operation}
            values = []
            for label, session, tool, params in [("legacy", legacy, old_tool, old_args),
                                                  ("gateway", gateway, new_tool, new_args)]:
                try:
                    values.append(await call(session, tool, params))
                    result[label + "_outcome"] = "parsed"
                except Exception as error:
                    values.append(None)
                    allowed = {"response_validation_error", "permission_denied", "not_found", "unauthorized",
                               "client_argument_error", "tool_returned_error", "unexpected_response_shape"}
                    result[label + "_outcome"] = str(error) if isinstance(error, ValueError) and str(error) in allowed else "call_failed"
            result["calls_succeeded"] = all(value is not None for value in values)
            if result["calls_succeeded"]:
                try:
                    result.update(compare_values(*values))
                except ValueError:
                    result["comparison_completed"] = False
                    result["error_code"] = "unexpected_collection_shape"
            report["checks"].append(result)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--project-name", help="Exact name on the first visible projects page; no fallback")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = asyncio.run(asyncio.wait_for(check(args.plugin_root.resolve(), args.workspace, args.project_name), timeout=180))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    raise SystemExit(0 if report.get("same_user") and not report.get("no_accessible_project")
                     and all(c.get("calls_succeeded", True) and c.get("comparison_completed", True)
                             for c in report["checks"]) else 1)
