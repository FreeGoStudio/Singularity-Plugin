import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'skills/prd/scripts'))
import requirement_workspace as rw


class Workspaces(unittest.TestCase):
    def test_merge_commit_is_the_prototype_input(self):
        record = {'source_sha': 'a' * 40, 'merged_sha': 'b' * 40, 'status': 'completed'}
        state = {'target_sha': 'b' * 40, 'config': {'adopted_sha': 'b' * 40}, 'adoptions': [record]}
        self.assertEqual(rw.completed_adoption(state, 'a' * 40), record)
        self.assertIsNone(rw.completed_adoption({**state, 'target_sha': 'c' * 40}, 'a' * 40))

    def test_document_draft_starts_at_requirement_target_not_main(self):
        rw.git(self.repo, 'switch', '-c', 'SING-18')
        (self.repo / 'prd.md').write_text('existing requirement\n')
        rw.git(self.repo, 'add', 'prd.md')
        rw.git(self.repo, 'commit', '-m', 'requirement baseline')
        target = rw.git(self.repo, 'rev-parse', 'HEAD')
        rw.git(self.repo, 'push', 'origin', 'SING-18')
        rw.git(self.repo, 'switch', 'main')
        draft = {**self.ident, 'branch': 'draft/SING-18'}
        result = rw.prepare(self.repo, self.work, draft, self.binding, 'SING-18')
        self.assertEqual(result['base_sha'], target)
        self.assertEqual((self.work / 'prd.md').read_text(), 'existing requirement\n')
        self.assertEqual(rw.git(self.repo, 'rev-parse', 'main'), self.base)

    def test_first_draft_creates_local_requirement_baseline_without_pushing(self):
        draft = {**self.ident, 'branch': 'draft/SING-18'}
        result = rw.prepare(self.repo, self.work, draft, self.binding, 'SING-18')
        self.assertEqual(rw.git(self.repo, 'rev-parse', 'SING-18'), self.base)
        self.assertEqual(result['base_sha'], self.base)
        self.assertEqual(rw.git(self.repo, 'ls-remote', 'origin', 'refs/heads/SING-18'), '')
        self.assertEqual(rw.prepare(self.repo, self.work, draft, self.binding, 'SING-18')['head'], result['head'])

    def test_completed_override_is_reusable_only_for_current_adopted_sha(self):
        record = {'source_sha': 'a' * 40, 'status': 'completed', 'kind': 'override'}
        state = {'target_sha': 'a' * 40, 'config': {'adopted_sha': 'a' * 40}, 'adoptions': [record]}
        self.assertEqual(rw.completed_adoption(state, 'a' * 40), record)
        self.assertIsNone(rw.completed_adoption(state, 'b' * 40))
        self.assertIsNone(rw.completed_adoption({**state, 'target_sha': 'b' * 40}, 'a' * 40))
        self.assertIsNone(rw.completed_adoption({**state, 'adoptions': [{**record, 'status': 'pending'}]}, 'a' * 40))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.test',
                                          'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@example.test'})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.remote = self.root / 'remote.git'
        self.repo = self.root / 'docs'
        subprocess.run(['git', 'init', '--bare', str(self.remote)], capture_output=True, check=True)
        subprocess.run(['git', 'clone', str(self.remote), str(self.repo)], capture_output=True, check=True)
        rw.git(self.repo, 'switch', '-c', 'main')
        (self.repo / 'prd.md').write_text('initial\n', encoding='utf-8')
        rw.git(self.repo, 'add', 'prd.md')
        rw.git(self.repo, 'commit', '-m', 'initial')
        rw.git(self.repo, 'push', 'origin', 'main')
        self.base = rw.git(self.repo, 'rev-parse', 'HEAD')
        self.binding = dict(schema_version=1, mcp_server='plane_acceptance', instance_url='https://example.test/mcp',
                            workspace='test', project_id='11111111-1111-1111-1111-111111111111',
                            project_name='Demo', project_identifier='SING')
        self.ident = rw.identity(self.binding,
                                 {'id': '22222222-2222-2222-2222-222222222222', 'project': self.binding['project_id'], 'sequence_id': 18},
                                 {'repository_id': 'docs-id', 'purpose': 'documentation', 'web_url': str(self.remote)}, 'documentation')
        self.work = self.root / 'work18'

    def prepare(self, ident=None, path=None):
        return rw.prepare(self.repo, path or self.work, ident or self.ident, self.binding)

    async def read(self, role, sha, path):
        content = subprocess.check_output(['git', '-C', str(self.remote), 'show', f'{sha}:{path}']).decode('utf-8')
        return {'commit_sha': sha, 'path': path, 'content': content}

    def submit(self, callback=None, paths=None):
        return asyncio.run(rw.submit(self.work, self.ident, paths or ['prd.md'], 'PRD change', callback or self.read, ['prd.md']))

    def test_prepare_isolated_and_resume_without_main_sync(self):
        # Existing base worktree modifications and branch must survive.
        (self.repo / 'prd.md').write_text('user work\n')
        first = self.prepare()
        self.assertEqual(first['base_sha'], self.base)
        self.assertEqual(rw.git(self.repo, 'branch', '--show-current'), 'main')
        self.assertEqual((self.repo / 'prd.md').read_text(), 'user work\n')
        self.assertEqual(rw.git(self.repo, 'ls-remote', 'origin', 'refs/heads/SING-18'), '')
        other = {**self.ident, 'branch': 'SING-19', 'item_id': '33333333-3333-3333-3333-333333333333'}
        self.prepare(other, self.root / 'work19')
        (self.work / 'prd.md').write_text('requirement 18\n')
        self.assertEqual((self.root / 'work19/prd.md').read_text(), 'initial\n')
        rw.git(self.repo, 'add', 'prd.md'); rw.git(self.repo, 'commit', '-m', 'new main')
        rw.git(self.repo, 'push', 'origin', 'main')
        again = self.prepare()
        self.assertEqual(again['base_sha'], first['base_sha'])
        self.assertEqual(again['head'], first['head'])
        self.assertEqual((self.work / 'prd.md').read_text(), 'requirement 18\n')

    def test_submit_fixed_commit_and_resume_from_remote(self):
        self.prepare()
        (self.work / 'prd.md').write_text('first review\n', encoding='utf-8')
        (self.work / 'unrelated.txt').write_text('do not commit')
        receipt = self.submit()
        self.assertEqual(receipt['status'], 'review_input_ready')
        self.assertEqual(rw.git(self.repo, 'ls-remote', 'origin', 'refs/heads/main').split()[0], self.base)
        self.assertIsNone(rw.git(self.work, 'show', f'{receipt["commit_sha"]}:unrelated.txt', optional=True))
        (self.work / 'prd.md').write_text('next review\n', encoding='utf-8')
        self.submit()
        old = asyncio.run(self.read('documentation', receipt['commit_sha'], 'prd.md'))
        self.assertEqual(old['content'], 'first review\n')
        clone = self.root / 'other-client'
        subprocess.run(['git', 'clone', str(self.remote), str(clone)], capture_output=True, check=True)
        restored = rw.prepare(clone, self.root / 'restored', self.ident, self.binding)
        self.assertEqual(restored['base_sha'], self.base)
        self.assertEqual((self.root / 'restored/prd.md').read_text(), 'next review\n')

    def test_platform_failure_never_records_ready_and_retry_works(self):
        self.prepare()
        (self.work / 'prd.md').write_text('new\n')
        async def fail(*args):
            raise rw.WorkspaceError('platform unavailable')
        with self.assertRaises(rw.WorkspaceError):
            self.submit(fail)
        reviews = rw.record_path(self.repo, self.ident).parent / 'reviews'
        self.assertFalse(reviews.exists())
        sha = rw.git(self.work, 'rev-parse', 'HEAD')
        self.assertEqual(self.submit()['commit_sha'], sha)

    def test_platform_wrong_version_rejected(self):
        self.prepare()
        async def wrong(role, sha, path):
            return {'commit_sha': self.base, 'path': path, 'content': 'initial\n'}
        with self.assertRaises(rw.WorkspaceError):
            self.submit(wrong)

    def test_staged_changes_and_push_remote_mismatch_preserved(self):
        self.prepare()
        (self.work / 'other.txt').write_text('user')
        rw.git(self.work, 'add', 'other.txt')
        with self.assertRaises(rw.WorkspaceError):
            self.submit()
        self.assertEqual(rw.git(self.work, 'diff', '--cached', '--name-only'), 'other.txt')
        rw.git(self.repo, 'remote', 'set-url', '--push', 'origin', str(self.root / 'wrong.git'))
        with self.assertRaises(rw.WorkspaceError):
            self.prepare()

    def test_unowned_branch_and_existing_directory_are_not_overwritten(self):
        rw.git(self.repo, 'branch', 'SING-18')
        with self.assertRaises(rw.WorkspaceError):
            self.prepare()
        self.assertFalse(self.work.exists())

    def test_hooks_are_honored(self):
        self.prepare()
        hook = rw.common_dir(self.repo) / 'hooks/pre-commit'
        hook.write_text('#!/bin/sh\nexit 1\n', encoding='utf-8')
        hook.chmod(0o755)
        (self.work / 'prd.md').write_text('new')
        with self.assertRaises(rw.WorkspaceError):
            self.submit()
        self.assertEqual(rw.git(self.repo, 'ls-remote', 'origin', 'refs/heads/SING-18'), '')

    def test_dual_repository_same_branch_separate_versions(self):
        docs = self.prepare()
        remote = self.root / 'prototype.git'
        clone = self.root / 'prototype'
        subprocess.run(['git', 'clone', '--bare', str(self.remote), str(remote)], capture_output=True, check=True)
        subprocess.run(['git', 'clone', '-b', 'main', str(remote), str(clone)], capture_output=True, check=True)
        ident = {**self.ident, 'role': 'prototype', 'repository_id': 'prototype-id', 'remote': rw.remote_identity(str(remote))}
        prototype = rw.prepare(clone, self.root / 'prototype18', ident, self.binding)
        self.assertEqual(docs['identity']['branch'], prototype['identity']['branch'])
        self.assertNotEqual(docs['head'], prototype['head'])
        self.assertNotEqual(docs['identity']['repository_id'], prototype['identity']['repository_id'])


if __name__ == '__main__':
    unittest.main()
