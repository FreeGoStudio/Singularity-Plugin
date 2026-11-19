"""Isolated regression tests; no live repositories or user state are modified."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import state


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = state.Store(self.root / 'records')
        self.code = self.root / 'code'
        self.code.mkdir()
        self.project = self.store.init(self.code, self.code, [self.code])['project_id']
        self.message = {'type': 'user_message', 'text': '只完成 A01；金额不得为负。',
                        'origin': 'fixture user message 1', 'scope': 'A01', 'supersedes': [], 'status': 'active'}
        self.store.put(self.project, 'source', self.message, 0, 'delivery', 'request')
        self.task = {'task_id': 'A01', 'source_ids': ['request'], 'acceptance': ['金额不得为负'],
                     'implementation': {'status': 'pending', 'evidence': []},
                     'verification': {'status': 'pending', 'evidence': []},
                     'final_acceptance': {'status': 'pending', 'evidence': []}}
        self.store.put(self.project, 'task', self.task, 0, 'delivery', 'A01')
        self.store.put(self.project, 'run', {'scope': 'A01', 'authorization_sources': ['request'], 'current_task': 'A01'}, 0, 'delivery')

    def test_same_name_and_runs_are_isolated(self):
        other = self.root / 'elsewhere' / 'code'
        p2 = self.store.init(other, other, [other])['project_id']
        self.assertNotEqual(self.project, p2)
        self.store.put(self.project, 'task', dict(self.task, task_id='other'), 0, 'other-run', 'A01')
        self.assertEqual(self.store.get(self.project, 'task', 'delivery', 'A01')['data']['task_id'], 'A01')
        self.assertEqual(self.store.init(self.code, other, [other])['project_id'], self.project)
        self.assertEqual(self.store.get(self.project, 'project')['data']['source_root'], state.canonical(self.code))

    def test_large_history_not_loaded_and_pages_preserve_raw_text(self):
        # Corrupt unrelated records prove resume does not load history.
        path = self.store.path(self.project, 'task', 'delivery', 'OLD')
        path.write_text('broken history', encoding='utf-8')
        large = dict(self.message, text='原始要求，不能被摘要替代。\n' * 3000)
        self.store.put(self.project, 'source', large, 0, 'delivery', 'long-request')
        result = self.store.resume(self.project, 'delivery')
        self.assertNotIn('原始要求', json.dumps(result, ensure_ascii=False))
        record = self.store.get(self.project, 'source', 'delivery', 'long-request')
        expected = json.dumps(record, ensure_ascii=False, indent=2)
        chunks = []
        for page in range(1, (len(expected) + 9999) // 10000 + 1):
            output = state.page_text(record, page)
            self.assertLessEqual(len(output), 12000)
            chunks.append(output.split('\n', 1)[1][:-1])
        self.assertEqual(''.join(chunks), expected)

    def test_stale_writer_and_lock_do_not_overwrite(self):
        path = self.store.path(self.project, 'task', 'delivery', 'A01')
        before = path.read_bytes()
        with self.assertRaisesRegex(state.StateError, 'Stale'):
            self.store.put(self.project, 'task', self.task, 0, 'delivery', 'A01')
        with state.locked(path):
            with self.assertRaisesRegex(state.StateError, 'lock exists'):
                self.store.put(self.project, 'task', self.task, 1, 'delivery', 'A01')
        self.assertEqual(path.read_bytes(), before)

    def test_atomic_replace_failure_keeps_previous_record(self):
        path = self.store.path(self.project, 'task', 'delivery', 'A01')
        before = path.read_bytes()
        with patch.object(state.os, 'replace', side_effect=OSError('simulated interruption')):
            with self.assertRaises(OSError):
                self.store.put(self.project, 'task', self.task, 1, 'delivery', 'A01')
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse(list(path.parent.glob('*.lock')))
        self.assertFalse(list(path.parent.glob('.state-*.tmp')))

    def test_corrupt_state_fails_without_rebuilding(self):
        path = self.store.path(self.project, 'task', 'delivery', 'A01')
        path.write_text('{bad', encoding='utf-8')
        with self.assertRaises(state.StateError):
            self.store.resume(self.project, 'delivery')
        with self.assertRaises(state.StateError):
            self.store.put(self.project, 'task', self.task, 1, 'delivery', 'A01')
        self.assertEqual(path.read_text(encoding='utf-8'), '{bad')

    def test_source_change_missing_and_range_shift(self):
        source = self.root / 'tasks.md'
        source.write_text('# Parent\nA01 amount >= 0\nA02 unrelated\n', encoding='utf-8')
        data = dict(state.fingerprint(source, 2, 2), locator='A01')
        self.store.put(self.project, 'source', data, 0, 'delivery', 'file')
        self.store.put(self.project, 'task', dict(self.task, source_ids=['request', 'file']), 1, 'delivery', 'A01')
        self.assertTrue(self.store.check(self.project, 'delivery')['ok'])
        source.write_text('# Parent\nInserted line\nA01 amount >= 0\n', encoding='utf-8')
        self.assertFalse(self.store.check(self.project, 'delivery')['ok'])
        source.unlink()
        self.assertFalse(self.store.check(self.project, 'delivery')['ok'])

    def test_original_message_immutable_and_superseded_reference_detected(self):
        with self.assertRaisesRegex(state.StateError, 'immutable'):
            self.store.put(self.project, 'source', dict(self.message, text='助手摘要'), 1, 'delivery', 'request')
        self.store.put(self.project, 'source', dict(self.message, status='superseded'), 1, 'delivery', 'request')
        self.assertFalse(self.store.check(self.project, 'delivery')['ok'])
        newer = dict(self.message, text='用户确认新的金额口径。', supersedes=['request'])
        self.store.put(self.project, 'source', newer, 0, 'delivery', 'confirmation')
        self.store.put(self.project, 'task', dict(self.task, source_ids=['confirmation']), 1, 'delivery', 'A01')
        self.store.put(self.project, 'run', {'scope': 'A01', 'authorization_sources': ['confirmation'], 'current_task': 'A01'}, 1, 'delivery')
        self.assertTrue(self.store.check(self.project, 'delivery')['ok'])

    def test_missing_confirmation_is_detected(self):
        self.store.put(self.project, 'task', dict(self.task, source_ids=['missing']), 1, 'delivery', 'A01')
        self.assertFalse(self.store.check(self.project, 'delivery')['ok'])

    def test_old_record_without_architecture_remains_readable_and_unchanged(self):
        path = self.store.path(self.project, 'task', 'delivery', 'A01')
        original = path.read_bytes()
        resumed = self.store.resume(self.project, 'delivery')
        self.assertNotIn('architecture_review', resumed['current_task']['data'])
        self.assertIn('missing review fields do not mean reviewed', resumed['notice'])
        self.assertTrue(self.store.check(self.project, 'delivery')['ok'])
        self.assertEqual(path.read_bytes(), original)

    def test_architecture_source_change_invalidates_source_consistency(self):
        source = self.root / 'architecture.md'
        source.write_text('# Storage\nWrites go through service.\n', encoding='utf-8')
        data = dict(state.fingerprint(source), locator='Storage', purpose='architecture')
        self.store.put(self.project, 'source', data, 0, 'delivery', 'architecture')
        review = {'source_ids': ['architecture'], 'conclusion': '更新经服务层完成，页面不直接写库。'}
        updated = dict(self.task, source_ids=['request', 'architecture'],
                       architecture_review=review, material_gaps=[])
        self.store.put(self.project, 'task', updated, 1, 'delivery', 'A01')
        self.assertTrue(self.store.check(self.project, 'delivery')['ok'])
        source.write_text('# Storage\nWrites require a transaction service.\n', encoding='utf-8')
        result = self.store.check(self.project, 'delivery')
        self.assertFalse(result['ok'])
        self.assertEqual(result['errors'][0]['source'], 'architecture')
        # Detection must not silently refresh the source or approve the review.
        self.assertEqual(self.store.get(self.project, 'source', 'delivery', 'architecture')['data'], data)
        self.assertEqual(self.store.get(self.project, 'task', 'delivery', 'A01')['data']['architecture_review'], review)

    def test_architecture_reference_cannot_bypass_source_check(self):
        review = {'source_ids': ['architecture'], 'conclusion': '使用应用服务。'}
        with self.assertRaisesRegex(state.StateError, 'also be listed'):
            self.store.put(self.project, 'task', dict(self.task, architecture_review=review), 1, 'delivery', 'A01')
        updated = dict(self.task, source_ids=['request', 'architecture'], architecture_review=review)
        self.store.put(self.project, 'task', updated, 1, 'delivery', 'A01')
        result = self.store.check(self.project, 'delivery')
        self.assertFalse(result['ok'])
        self.assertEqual(result['errors'][0]['source'], 'architecture')

    def test_missing_architecture_can_record_impact_without_forced_source(self):
        review = {'source_ids': [], 'conclusion': '未发现架构文档；现有服务实现足以支持文案修改，不改变依赖。'}
        updated = dict(self.task, architecture_review=review, material_gaps=['缺架构文档；本项不改变结构。'])
        self.store.put(self.project, 'task', updated, 1, 'delivery', 'A01')
        restored = self.store.resume(self.project, 'delivery')['current_task']['data']
        self.assertEqual(restored['architecture_review'], review)
        self.assertEqual(restored['material_gaps'], updated['material_gaps'])
        self.assertEqual(restored['final_acceptance']['status'], 'pending')

    def test_optional_metadata_round_trip_and_types(self):
        annotated = dict(self.message, purpose='confirmation')
        self.store.put(self.project, 'source', annotated, 0, 'delivery', 'annotated')
        self.assertEqual(self.store.get(self.project, 'source', 'delivery', 'annotated')['data'], annotated)
        run = self.store.get(self.project, 'run', 'delivery')['data']
        run['selection_note'] = '仅推荐 A01：前置已核实，详情见任务来源；不执行。'
        self.store.put(self.project, 'run', run, 1, 'delivery')
        self.assertEqual(self.store.get(self.project, 'run', 'delivery')['data']['selection_note'], run['selection_note'])
        invalid = [dict(self.task, architecture_review=[]),
                   dict(self.task, architecture_review={'source_ids': [], 'conclusion': ''}),
                   dict(self.task, material_gaps='unknown'),
                   dict(self.task, material_gaps=[''])]
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(state.StateError):
                self.store.put(self.project, 'task', data, 1, 'delivery', 'A01')
        with self.assertRaises(state.StateError):
            self.store.put(self.project, 'source', dict(self.message, purpose=[]), 0, 'delivery', 'invalid')

    def test_summary_is_separate_from_verbatim_requirement(self):
        misleading = dict(self.task, acceptance=['允许负数'], next_candidate='实现负数')
        self.store.put(self.project, 'task', misleading, 1, 'delivery', 'A01')
        original = self.store.get(self.project, 'source', 'delivery', 'request')['data']['text']
        self.assertEqual(original, self.message['text'])
        # The tool intentionally does not certify semantic consistency.
        self.assertIn('require review', self.store.check(self.project, 'delivery')['notice'])

    def test_external_blocker_and_findings_remain_separate(self):
        data = dict(self.task, implementation={'status': 'complete', 'evidence': ['existing code']},
                    verification={'status': 'passed', 'evidence': ['unit checks']},
                    final_acceptance={'status': 'waiting_device', 'evidence': []},
                    out_of_scope_findings=['unrelated display bug'])
        self.store.put(self.project, 'task', data, 1, 'delivery', 'A01')
        current = self.store.resume(self.project, 'delivery')['current_task']['data']
        self.assertEqual(current['final_acceptance']['status'], 'waiting_device')
        self.assertEqual(current['acceptance'], self.task['acceptance'])
        self.assertEqual(current['out_of_scope_findings'], ['unrelated display bug'])

    def test_invalid_id_and_incomplete_record(self):
        with self.assertRaises(state.StateError):
            self.store.path(self.project, 'task', 'delivery', '../escape')
        with self.assertRaises(state.StateError):
            self.store.put(self.project, 'task', {'task_id': 'A02'}, 0, 'delivery', 'A02')

    def test_read_only_cli_does_not_create_store(self):
        empty = self.root / 'missing-records'
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(state.main(['--store', str(empty), 'list', '--project-root', str(self.code)]), 0)
        self.assertFalse(empty.exists())

    def test_cli_put_get_and_check_failure_exit(self):
        data = dict(self.task, source_ids=['missing-confirmation'])
        incoming = self.root / 'input.json'
        incoming.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        base = ['--store', str(self.store.root)]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = state.main(base + ['put', '--project', self.project, '--run', 'delivery',
                                     '--kind', 'task', '--id', 'A01', '--input', str(incoming),
                                     '--expected-revision', '1'])
        self.assertEqual(code, 0)
        self.assertIn('"revision": 2', out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(state.main(base + ['get', '--project', self.project, '--run', 'delivery',
                                                '--kind', 'task', '--id', 'A01']), 0)
            self.assertEqual(state.main(base + ['check', '--project', self.project, '--run', 'delivery']), 2)

    def test_invalid_pagination_does_not_mutate(self):
        incoming = self.root / 'input.json'
        incoming.write_text(json.dumps(self.task), encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()):
            code = state.main(['--store', str(self.store.root), 'put', '--project', self.project,
                               '--run', 'delivery', '--kind', 'task', '--id', 'A01',
                               '--input', str(incoming), '--expected-revision', '1', '--page', '2'])
        self.assertEqual(code, 2)
        self.assertEqual(self.store.get(self.project, 'task', 'delivery', 'A01')['revision'], 1)

    def test_explicit_rebind_preserves_identity(self):
        destination = self.root / 'moved'
        with contextlib.redirect_stdout(io.StringIO()):
            code = state.main(['--store', str(self.store.root), 'rebind', '--project', self.project,
                               '--project-root', str(destination), '--expected-revision', '1'])
        self.assertEqual(code, 0)
        self.assertEqual(self.store.matching(destination)[0]['project_id'], self.project)
        self.assertEqual(self.store.init(destination, destination, [destination])['project_id'], self.project)
        with self.assertRaises(state.StateError):
            self.store.init(self.code, self.code, [self.code])

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.code), *args], text=True, encoding='utf-8').strip()

    def test_git_recovery_reads_real_commit_preserving_user_changes(self):
        self.git('init', '-q')
        self.git('config', 'user.name', 'Skill Test')
        self.git('config', 'user.email', 'skill-test@example.invalid')
        (self.code / 'app.txt').write_text('baseline\n')
        (self.code / 'user.txt').write_text('original\n')
        self.git('add', 'app.txt', 'user.txt')
        self.git('commit', '-qm', 'baseline')
        baseline = self.git('rev-parse', 'HEAD')
        (self.code / 'user.txt').write_text('user staged work\n')
        self.git('add', 'user.txt')
        staged = self.git('diff', '--cached', '--', 'user.txt')
        (self.code / 'app.txt').write_text('amount >= 0\n')
        # Fixture represents independently validated task-only commit.
        self.git('add', 'app.txt')
        self.git('commit', '--only', '-qm', 'A01 enforce nonnegative amount', '--', 'app.txt')
        delivered = self.git('rev-parse', 'HEAD')
        self.assertNotEqual(baseline, delivered)
        before = self.git('status', '--porcelain')
        head_before = self.git('rev-parse', 'HEAD')
        # Checkpoint is intentionally stale after a successful commit.
        self.store.resume(self.project, 'delivery')
        self.store.check(self.project, 'delivery')
        self.assertEqual(self.git('diff', '--cached', '--', 'user.txt'), staged)
        self.assertEqual(self.git('status', '--porcelain'), before)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head_before)
        self.assertEqual(self.git('show', '--format=', '--name-only', delivered), 'app.txt')
        reconciled = dict(self.task, implementation={'status': 'complete', 'evidence': [delivered]},
                          commits=[{'repository': str(self.code), 'hash': delivered}])
        self.store.put(self.project, 'task', reconciled, 1, 'delivery', 'A01')
        self.assertEqual(self.git('rev-parse', 'HEAD'), delivered)
        # Recording failed verification must not create a commit.
        failed = dict(reconciled, verification={'status': 'failed', 'evidence': ['fixture failure']})
        self.store.put(self.project, 'task', failed, 2, 'delivery', 'A01')
        self.assertEqual(self.git('rev-parse', 'HEAD'), delivered)
        self.assertEqual(self.git('diff', '--cached', '--', 'user.txt'), staged)


if __name__ == '__main__':
    unittest.main(verbosity=2)
