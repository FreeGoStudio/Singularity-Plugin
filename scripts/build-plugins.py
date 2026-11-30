"""Build allowlisted plugin bundles and one shared MCP runtime from canonical sources."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SKILLS = {"requirements": ["prd", "prototype-publish"], "development": ["development", "task-list-development"]}
RUNTIME_FILES = [".mcp.json", "scripts/account_gateway.py", "scripts/plane_mcp.py", "scripts/prototype_mcp.py", "scripts/check-plane-mcp.py", "scripts/check-prototype-mcp.py"]


def build(root=ROOT):
    manifests = {key: json.loads((root / f"plugins/{key}/.codex-plugin/plugin.json").read_text(encoding="utf-8")) for key in SKILLS}
    versions = {m["version"] for m in manifests.values()}
    if len(versions) != 1:
        raise ValueError("Both plugins and shared runtime must use the same release version")
    version = versions.pop()
    output = root / ".dist" / version
    for key, skills in SKILLS.items():
        package = output / key
        (package / ".codex-plugin").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / f"plugins/{key}/.codex-plugin/plugin.json", package / ".codex-plugin/plugin.json")
        # One canonical closeout rule is distributed with each independent plugin.
        (package / "references").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / "references/commit-closeout.md", package / "references/commit-closeout.md")
        for skill in skills:
            shutil.copytree(root / "skills" / skill, package / "skills" / skill,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), dirs_exist_ok=True)
        # These scripts are available for project connection setup/verification, but
        # packages contain no MCP configuration and do not launch extra processes.
        helpers = ["scripts/prototype_mcp.py", "scripts/check-prototype-mcp.py"]
        if key == "requirements":
            helpers.append("scripts/account_gateway.py")
        for relative in helpers:
            target = package / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / relative, target)
    runtime = output / "runtime"
    for relative in RUNTIME_FILES:
        target = runtime / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / relative, target)
    receipt = {}
    for path in sorted(output.rglob("*")):
        if path.is_file() and path.name != "bundle-hashes.json":
            if any(part in {".git", ".local", "__pycache__", "node_modules"} for part in path.relative_to(output).parts):
                raise ValueError("Unexpected local artifact in package")
            receipt[path.relative_to(output).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    (output / "bundle-hashes.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    return output


if __name__ == "__main__":
    print(build())
