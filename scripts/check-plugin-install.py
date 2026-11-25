"""Verify two installed native plugin packages and one shared host MCP registration."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def check():
    home = Path(os.environ.get('CODEX_HOME', Path.home()/'.codex'))
    status = json.loads(subprocess.check_output(['codex','plugin','list','--marketplace','singularity-local','--json'],text=True,encoding='utf-8'))
    installed = {p['pluginId']: p for p in status['installed']}
    version = None
    for key in ('requirements','development'):
        manifest = json.loads((ROOT/f'plugins/{key}/.codex-plugin/plugin.json').read_text(encoding='utf-8'))
        version = manifest['version']
        identity = f'singularity-{key}@singularity-local'
        assert installed[identity]['installed'] and installed[identity]['enabled']
        assert installed[identity]['version'] == version
        source = ROOT/'.dist'/version/key
        cache = home/'plugins/cache/singularity-local'/f'singularity-{key}'/version
        expected = {p.relative_to(source):p.read_bytes() for p in source.rglob('*') if p.is_file()}
        actual = {p.relative_to(cache):p.read_bytes() for p in cache.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
        assert expected == actual, f'Installed package differs: {key}'
        assert not (cache/'.mcp.json').exists()
    config = tomllib.loads((home/'config.toml').read_text(encoding='utf-8'))
    assert not config.get('plugins',{}).get('singularity@singularity-local',{}).get('enabled',False)
    runtime = home/'singularity/runtime'/version
    definitions = json.loads((ROOT/'.mcp.json').read_text(encoding='utf-8'))['mcpServers']
    for name, definition in definitions.items():
        entry = config['mcp_servers'][name]
        assert entry['enabled'] and Path(entry['cwd']) == runtime
        assert entry['args'] == [str(runtime/a) if a.startswith('scripts/') else a for a in definition['args']]
    for path in (ROOT/'.dist'/version/'runtime').rglob('*'):
        if path.is_file():
            assert path.read_bytes() == (runtime/path.relative_to(ROOT/'.dist'/version/'runtime')).read_bytes()
    for old in ('plane','plane_acceptance'):
        if old in config['mcp_servers']:
            assert not config['mcp_servers'][old].get('enabled',True)
    registry = Path(os.environ.get('SINGULARITY_PROTOTYPE_CONFIG',home/'singularity-prototypes.json'))
    if registry.exists():
        urls = {value for project in json.loads(registry.read_text(encoding='utf-8'))['projects'].values() for value in project.values() if isinstance(value, str) and value.startswith(('http://', 'https://'))}
        assert not any(entry.get('enabled',True) and entry.get('url') in urls for name,entry in config['mcp_servers'].items() if name not in definitions)
    print(json.dumps({'passed':True,'version':version,'enabledPlugins':['singularity-requirements','singularity-development'],'sharedMcpServers':list(definitions),'duplicateRegistrations':0}))


if __name__ == '__main__':
    check()
