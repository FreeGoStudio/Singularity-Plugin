"""Business acceptance checks for directory project binding (no live writes)."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('binding', ROOT / 'skills/prd/scripts/project_binding.py')
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)
PROJECT = 'c503b58e-69b5-40d7-a1f1-6eadab6be78e'
OTHER = 'e4e8a54b-b57c-4f2a-b676-4cfb31cfde5d'


class ProjectBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root / 'business'
        self.repo.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True)
        self.child = self.repo / 'src' / 'ui'
        self.child.mkdir(parents=True)
        self.selection = dict(schema_version=1, mcp_server='plane-test',
                              instance_url='https://plane.test/mcp', workspace='team',
                              project_id=PROJECT, project_name='原名称', project_identifier='DEMO')

    def test_first_run_prompts_without_writing(self):
        result = binding.read(self.child)
        self.assertEqual(result['status'], 'unbound')
        self.assertEqual(Path(result['config_path']), self.repo / binding.CONFIG)
        self.assertIn('项目名称搜索', result['prompt'])
        self.assertFalse((self.repo / binding.CONFIG).exists())

    def test_initialization_discovers_account_projects_then_reuses_binding(self):
        result = binding.read(self.child, initializing=True)
        self.assertEqual(result['next'], 'list_account_projects')
        self.assertNotIn('prompt', result)
        binding.save(self.repo, self.selection)
        self.assertEqual(binding.read(self.child, initializing=True)['binding'], self.selection)

    def test_selection_saves_uuid_and_subdirectory_reuses_it(self):
        binding.save(self.child, self.selection)
        result = binding.read(self.child)
        self.assertEqual(result['binding']['project_id'], PROJECT)
        self.assertEqual(result['verification'], 'required')
        self.assertEqual(Path(result['config_path']), self.repo / binding.CONFIG)

    def test_rename_keeps_identity(self):
        binding.save(self.repo, self.selection)
        binding.save(self.child, {**self.selection, 'project_name': '新名称', 'project_identifier': 'NEW'})
        result = binding.read(self.repo)['binding']
        self.assertEqual(result['project_id'], PROJECT)
        self.assertEqual(result['project_name'], '新名称')

    def test_same_name_never_switches_identity_implicitly(self):
        binding.save(self.repo, self.selection)
        path = self.repo / binding.CONFIG
        before = path.read_bytes()
        for changes in ({'project_id': OTHER}, {'workspace': 'other'}, {'instance_url': 'https://other.test/mcp'}):
            with self.assertRaises(ValueError):
                binding.save(self.repo, {**self.selection, **changes})
            self.assertEqual(path.read_bytes(), before)
        binding.save(self.repo, {**self.selection, 'project_id': OTHER}, replace=True)
        self.assertEqual(binding.read(self.repo)['binding']['project_id'], OTHER)

    def test_does_not_inherit_outside_repo_or_from_other_repo(self):
        binding.save(self.root, self.selection)
        self.assertEqual(binding.read(self.child)['status'], 'unbound')
        binding.save(self.repo, self.selection)
        nested = self.child / 'nested-repo'
        nested.mkdir()
        subprocess.run(['git', 'init', '-q', str(nested)], check=True)
        self.assertEqual(binding.read(nested)['status'], 'unbound')

    def test_non_git_checks_only_current_directory(self):
        binding.save(self.root, self.selection)
        plain = self.root / 'plain'
        plain.mkdir()
        self.assertEqual(binding.read(plain)['status'], 'unbound')
        binding.save(plain, self.selection)
        self.assertTrue((plain / binding.CONFIG).exists())

    def test_git_worktree_uses_its_own_root(self):
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Binding Test',
                        '-c', 'user.email=binding@example.test', 'commit', '--allow-empty', '-qm', 'fixture'], check=True)
        worktree = self.root / 'worktree'
        subprocess.run(['git', '-C', str(self.repo), 'worktree', 'add', '--detach', '-q', str(worktree)], check=True)
        binding.save(self.repo, self.selection)
        self.assertEqual(binding.read(worktree)['status'], 'unbound')
        binding.save(worktree, {**self.selection, 'project_id': OTHER})
        self.assertEqual(binding.read(worktree)['binding']['project_id'], OTHER)
        self.assertEqual(binding.read(self.repo)['binding']['project_id'], PROJECT)

    def test_nearest_binding_wins(self):
        binding.save(self.repo, self.selection)
        path = self.child / binding.CONFIG
        path.parent.mkdir()
        path.write_text(json.dumps({**self.selection, 'project_id': OTHER}), encoding='utf-8')
        self.assertEqual(binding.read(self.child)['binding']['project_id'], OTHER)

    def test_bad_configuration_is_not_overwritten(self):
        path = self.repo / binding.CONFIG
        path.parent.mkdir()
        for content in ('not json', '{"schema_version":2}', '[]'):
            path.write_text(content, encoding='utf-8')
            with self.assertRaises(ValueError):
                binding.save(self.repo, self.selection)
            self.assertEqual(path.read_text(encoding='utf-8'), content)

    def test_links_extract_project_and_browse_identity(self):
        result = binding.parse_link(f'https://plane.test/team/projects/{PROJECT}/issues/{OTHER}?view=list#top')
        self.assertEqual(result['project_id'], PROJECT)
        self.assertEqual(result['workspace'], 'team')
        result = binding.parse_link('https://plane.test/team/browse/MY-PROJECT-12/')
        self.assertEqual(result['project_identifier'], 'MY-PROJECT')
        self.assertEqual(result['sequence_id'], 12)
        for url in ('file:///team/projects/' + PROJECT, 'https://plane.test/team/projects/not-a-uuid',
                    'https://user:secret@plane.test/team/projects/' + PROJECT):
            with self.assertRaises(ValueError):
                binding.parse_link(url)

    def test_binding_cannot_store_credentials_or_unknown_fields(self):
        for changes in ({'token': 'secret'}, {'instance_url': 'https://plane.test/mcp?token=secret'},
                        {'instance_url': 'https://user:secret@plane.test/mcp'}):
            with self.assertRaises(ValueError):
                binding.save(self.repo, {**self.selection, **changes})
        self.assertFalse((self.repo / binding.CONFIG).exists())

    def test_cli_unbound_and_save(self):
        script = str(ROOT / 'skills/prd/scripts/project_binding.py')
        import sys
        result = subprocess.run([sys.executable, script, 'read', '--cwd', str(self.child)],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'unbound')
        selection = self.root / 'selection.json'
        selection.write_text(json.dumps(self.selection), encoding='utf-8')
        result = subprocess.run([sys.executable, script, 'save', '--cwd', str(self.child), '--selection', str(selection)],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['binding']['project_id'], PROJECT)


if __name__ == '__main__':
    unittest.main()
