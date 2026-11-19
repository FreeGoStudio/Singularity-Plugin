# /// script
# requires-python = ">=3.11"
# dependencies = ["tomlkit==0.13.3"]
# ///
"""Register one shared runtime; preserve credentials and old caches."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import tomllib
import tomlkit


def configure(document, runtime, definitions, prototype_urls):
    servers = document.setdefault("mcp_servers", tomlkit.table())
    for name, definition in definitions.items():
        previous = servers.get(name)
        if previous and "/singularity/runtime/" not in str(previous.get("cwd", "")).replace("\\", "/"):
            raise ValueError(f"Existing non-managed registration conflicts with {name}")
        entry = dict(definition)
        entry["cwd"] = str(runtime)
        entry["args"] = [str(runtime / a) if a.startswith("scripts/") else a for a in entry["args"]]
        entry["enabled"] = True
        if previous != entry:
            servers[name] = entry
    disabled = []
    for name, entry in servers.items():
        if name not in definitions and (name in {"plane", "plane_acceptance"} or entry.get("url") in prototype_urls):
            if entry.get("enabled", True):
                entry["enabled"] = False
                disabled.append(name)
    legacy = document.get("plugins", {}).get("singularity@singularity-local")
    if legacy is not None:
        legacy["enabled"] = False
    return disabled


def install(bundle, codex_home):
    source = bundle / "runtime"
    runtime = codex_home / "singularity" / "runtime" / bundle.name
    if runtime.exists():
        expected = {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()}
        actual = {p.relative_to(runtime): p.read_bytes() for p in runtime.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        if expected != actual:
            raise ValueError("Runtime version differs; increment version instead of overwriting")
    else:
        runtime.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, runtime)
    config = codex_home / "config.toml"
    original = config.read_text(encoding="utf-8") if config.exists() else ""
    document = tomlkit.parse(original)
    registry = Path(os.environ.get("SINGULARITY_PROTOTYPE_CONFIG", codex_home / "singularity-prototypes.json"))
    projects = json.loads(registry.read_text(encoding="utf-8")).get("projects", {}) if registry.exists() else {}
    urls = {url for entry in projects.values() for url in entry.values() if isinstance(url, str) and url.startswith(("http://", "https://"))}
    definitions = json.loads((source / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    disabled = configure(document, runtime, definitions, urls)
    updated = tomlkit.dumps(document)
    parsed = tomllib.loads(updated)
    assert all(parsed["mcp_servers"][name]["enabled"] for name in definitions)
    if original != updated:
        if config.exists():
            backups = codex_home / "singularity" / "config-backups"
            backups.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(config, backups / f"config-{datetime.now():%Y%m%d-%H%M%S-%f}.toml")
        temporary = config.with_name("config.singularity.tmp")
        temporary.write_text(updated, encoding="utf-8")
        temporary.replace(config)
    print(json.dumps({"runtime": str(runtime), "servers": list(definitions), "disabledDuplicateRegistrations": disabled, "legacyPluginEnabled": False}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--codex-home", type=Path, default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")))
    args = parser.parse_args()
    install(args.bundle.resolve(), args.codex_home.resolve())
