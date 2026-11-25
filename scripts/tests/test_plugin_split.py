import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
import tomlkit

ROOT = Path(__file__).resolve().parents[2]


def module(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), ROOT / 'scripts' / (name+'.py'))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class PluginSplitTests(unittest.TestCase):
    def test_independent_bundles_without_duplicate_mcp(self):
        builder = module('build-plugins')
        output = builder.build()
        expected = {'requirements': {'prd', 'prototype-publish'}, 'development': {'development', 'task-list-development'}}
        for key, skills in expected.items():
            package = output / key
            manifest = json.loads((package / '.codex-plugin/plugin.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['name'], 'singularity-'+key)
            self.assertNotIn('mcpServers', manifest)
            self.assertFalse((package / '.mcp.json').exists())
            self.assertEqual((package / 'references/commit-closeout.md').read_bytes(),
                             (ROOT / 'references/commit-closeout.md').read_bytes())
            self.assertEqual({p.name for p in (package / 'skills').iterdir()}, skills)
            for p in (package / 'skills').rglob('*.md'):
                for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
                    target = target.split('#')[0]
                    if target and '://' not in target and not target.startswith('<'):
                        self.assertTrue((p.parent / target).is_file(), (p,target))
            self.assertFalse((package / '.git').exists())
            self.assertFalse((package / '.local').exists())
        self.assertTrue((output / 'runtime/scripts/plane_mcp.py').is_file())

    def test_shared_registration_idempotent_preserves_auth_and_other_plugins(self):
        installer = module('install-shared-runtime')
        data = tomlkit.parse('''# preserve comment
[mcp_servers.plane]
command="legacy"
enabled=true
[mcp_servers.plane.env]
TOKEN="test-private"
[mcp_servers.old_preview]
url="http://localhost:6006/mcp"
[mcp_servers.unrelated]
url="http://localhost:9000/mcp"
[plugins."singularity@singularity-local"]
enabled=true
[plugins."another@marketplace"]
enabled=true
''')
        definitions = json.loads((ROOT / '.mcp.json').read_text(encoding='utf-8'))['mcpServers']
        runtime = Path('/tmp/singularity/runtime/0.4.0')
        installer.configure(data, runtime, definitions, {'http://localhost:6006/mcp'})
        first = tomlkit.dumps(data)
        installer.configure(data, runtime, definitions, {'http://localhost:6006/mcp'})
        self.assertEqual(tomlkit.dumps(data), first)
        self.assertEqual(data['mcp_servers']['plane']['env']['TOKEN'], 'test-private')
        self.assertFalse(data['mcp_servers']['plane']['enabled'])
        self.assertFalse(data['mcp_servers']['old_preview']['enabled'])
        self.assertNotIn('enabled', data['mcp_servers']['unrelated'])
        self.assertFalse(data['plugins']['singularity@singularity-local']['enabled'])
        self.assertTrue(data['plugins']['another@marketplace']['enabled'])
        self.assertEqual(len([key for key in data['mcp_servers'] if key.startswith('singularity_')]),3)

    def test_conflicting_registration_is_not_overwritten(self):
        installer = module('install-shared-runtime')
        data = tomlkit.parse('[mcp_servers.singularity_plane]\ncommand="custom"\n')
        with self.assertRaises(ValueError):
            installer.configure(data, Path('/tmp/singularity/runtime/0.4.0'), {'singularity_plane': {}}, set())
        self.assertEqual(data['mcp_servers']['singularity_plane']['command'], 'custom')


if __name__ == '__main__':
    unittest.main()
