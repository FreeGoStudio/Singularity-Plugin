"""Validate that the unification audit accounts for every captured operation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/mcp-unification"


def verify(root=ROOT):
    contracts = json.loads((root / "tool-contracts.json").read_text(encoding="utf-8"))
    coverage = json.loads((root / "coverage.json").read_text(encoding="utf-8"))
    for name, server in contracts["servers"].items():
        canonical = json.dumps(server["tools"], sort_keys=True, ensure_ascii=False).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        assert digest == server["contract_sha256"] == coverage["source_contract_hashes"][name], name
        assert server["tool_count"] == len(server["tools"]), name
        assert len({tool["name"] for tool in server["tools"]}) == server["tool_count"], name
    expected = set()
    for tool in contracts["servers"]["singularity_plane"]["tools"]:
        actions = tool["inputSchema"].get("properties", {}).get("action", {}).get("enum", [])
        expected.update((tool["name"], action) for action in actions or ["__single__"])
    rows = coverage["legacy_operations"]
    actual = {(row["tool"], row["action"]) for row in rows}
    assert len(actual) == len(rows), "Duplicate operation rows"
    assert actual == expected, f"Unaccounted operations: {expected ^ actual}"
    gateway = {tool["name"] for tool in contracts["servers"]["singularity_plane_acceptance"]["tools"]}
    assert gateway == set(coverage["gateway_tools_to_preserve"]), "Gateway tools omitted"
    for row in rows:
        assert set(row["gateway_candidates"]) <= gateway, row
        assert row["status"] in {"candidate_requires_parity", "retain_legacy"}, row
        assert row["parity_verified"] is False, "This baseline has no live parity proof"
        assert bool(row["gateway_candidates"]) == (row["status"] == "candidate_requires_parity"), row
    print(f"PASS: {len(expected)} legacy operations and {len(gateway)} Gateway tools accounted for; none retired")


if __name__ == "__main__":
    verify()
