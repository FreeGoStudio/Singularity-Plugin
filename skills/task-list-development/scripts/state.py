#!/usr/bin/env python3
"""External, bounded task state. No business-file writes or Git mutations."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile


class StateError(Exception):
    pass


def canonical(value):
    return os.path.normcase(str(Path(value).expanduser().resolve()))


def project_id(value):
    return hashlib.sha256(canonical(value).encode('utf-8')).hexdigest()[:24]


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value):
        raise StateError('Invalid storage ID; use 1-80 ASCII letters, digits, _ or -')
    return value


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise StateError(f'Cannot read JSON {path}: {exc}') from exc


def read_record(path):
    value = read_json(path)
    if (not isinstance(value, dict) or value.get('schema_version') != 1
            or type(value.get('revision')) is not int or value['revision'] < 1
            or not isinstance(value.get('data'), dict)):
        raise StateError(f'Invalid record envelope: {path}')
    return value


def require(data, name, kind):
    if not isinstance(data.get(name), kind):
        raise StateError(f'{name} must be {kind.__name__}')


def ids(data, name):
    require(data, name, list)
    for item in data[name]:
        identifier(item)


def validate(kind, data):
    if not isinstance(data, dict):
        raise StateError('Input must be a JSON object containing data fields, not an envelope')
    if kind == 'project':
        for key in ('project_root', 'source_root'):
            require(data, key, str)
            if not Path(data[key]).is_absolute():
                raise StateError(f'{key} must be absolute')
        require(data, 'code_roots', list)
        if not all(isinstance(p, str) and Path(p).is_absolute() for p in data['code_roots']):
            raise StateError('code_roots must contain absolute paths')
    elif kind == 'run':
        require(data, 'scope', str)
        if 'selection_note' in data:
            require(data, 'selection_note', str)
        ids(data, 'authorization_sources')
        if not data['scope'].strip() or not data['authorization_sources']:
            raise StateError('run requires a scope and authorization source')
        if 'current_task' not in data:
            raise StateError('current_task is required (may be null)')
        if data['current_task'] is not None:
            identifier(data['current_task'])
    elif kind == 'task':
        require(data, 'task_id', str)
        ids(data, 'source_ids')
        require(data, 'acceptance', list)
        if not data['source_ids'] or not data['acceptance']:
            raise StateError('task requires source_ids and acceptance')
        for key in ('implementation', 'verification', 'final_acceptance'):
            require(data, key, dict)
            require(data[key], 'status', str)
            if 'evidence' not in data[key]:
                raise StateError(f'{key}.evidence is required')
        if 'architecture_review' in data:
            require(data, 'architecture_review', dict)
            review = data['architecture_review']
            ids(review, 'source_ids')
            require(review, 'conclusion', str)
            if not review['conclusion'].strip():
                raise StateError('architecture_review.conclusion must not be empty')
            if not set(review['source_ids']).issubset(data['source_ids']):
                raise StateError('Architecture sources must also be listed in task source_ids')
        if 'material_gaps' in data:
            require(data, 'material_gaps', list)
            if not all(isinstance(item, str) and item.strip() for item in data['material_gaps']):
                raise StateError('material_gaps must contain nonempty descriptions with impact')
    elif kind == 'source':
        if 'purpose' in data:
            require(data, 'purpose', str)
            if not data['purpose'].strip():
                raise StateError('source purpose must not be empty')
        if data.get('type') == 'file':
            for key in ('path', 'locator', 'sha256'):
                require(data, key, str)
            if not Path(data['path']).is_absolute() or not re.fullmatch(r'[0-9a-f]{64}', data['sha256']):
                raise StateError('file source requires absolute path and SHA-256')
            line_range(data.get('start_line'), data.get('end_line'))
        elif data.get('type') == 'user_message':
            for key in ('text', 'origin', 'scope'):
                require(data, key, str)
                if not data[key].strip():
                    raise StateError(f'{key} must not be empty')
            ids(data, 'supersedes')
            if data.get('status') not in ('active', 'superseded'):
                raise StateError('user_message status must be active or superseded')
        else:
            raise StateError('source type must be file or user_message')


def line_range(start, end):
    if start is None and end is None:
        return
    if type(start) is not int or type(end) is not int or start < 1 or end < start:
        raise StateError('Provide both start/end lines, with 1 <= start <= end')


def fingerprint(path, start=None, end=None):
    line_range(start, end)
    try:
        content = Path(path).read_text(encoding='utf-8-sig')
    except (OSError, UnicodeError) as exc:
        raise StateError(f'Cannot read source {path}: {exc}') from exc
    if start is not None:
        lines = content.splitlines(keepends=True)
        if end > len(lines):
            raise StateError(f'Source line range no longer exists: {path}')
        content = ''.join(lines[start - 1:end])
    result = {'type': 'file', 'path': canonical(path), 'sha256': hashlib.sha256(content.encode('utf-8')).hexdigest()}
    if start is not None:
        result.update(start_line=start, end_line=end)
    return result


@contextmanager
def locked(path):
    lock = path.with_name(path.name + '.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise StateError(f'Writer lock exists; verify owner before manual recovery: {lock}') from exc
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        lock.unlink()


def write_record(path, data, expected, kind, allow_rebind=False):
    validate(kind, data)
    with locked(path):
        old = read_record(path) if path.exists() else None
        revision = old['revision'] if old else 0
        if expected != revision:
            raise StateError(f'Stale revision: expected {expected}, actual {revision}; reread before writing')
        if old and kind == 'project' and not allow_rebind:
            if canonical(old['data']['project_root']) != canonical(data['project_root']):
                raise StateError('Use rebind to change project_root')
        if old and kind == 'source' and old['data'].get('type') == 'user_message':
            before = {k: v for k, v in old['data'].items() if k != 'status'}
            after = {k: v for k, v in data.items() if k != 'status'}
            if before != after:
                raise StateError('Original user message is immutable; create a new source')
        record = {'schema_version': 1, 'revision': revision + 1,
                  'updated_at': datetime.now(timezone.utc).isoformat(), 'data': data}
        temporary = None
        try:
            fd, temporary = tempfile.mkstemp(prefix='.state-', suffix='.tmp', dir=path.parent)
            with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
                json.dump(record, stream, ensure_ascii=False, indent=2)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return record


class Store:
    def __init__(self, root=None):
        home = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
        self.root = Path(root).expanduser().resolve() if root else home / 'task-list-development'

    def path(self, project, kind, run=None, key=None):
        base = self.root / 'projects' / identifier(project)
        if kind == 'project':
            return base / 'project.json'
        base = base / 'runs' / identifier(run)
        if kind == 'run':
            return base / 'run.json'
        if kind not in ('task', 'source'):
            raise StateError('Invalid record kind')
        return base / (kind + 's') / (identifier(key) + '.json')

    def get(self, project, kind, run=None, key=None):
        record = read_record(self.path(project, kind, run, key))
        validate(kind, record['data'])
        return record

    def matching(self, root):
        matches = []
        for path in sorted((self.root / 'projects').glob('*/project.json')):
            record = read_record(path)
            validate('project', record['data'])
            if canonical(record['data']['project_root']) == canonical(root):
                matches.append({'project_id': path.parent.name, 'revision': record['revision']})
        return matches

    def init(self, root, source, codes):
        matches = self.matching(root)
        if len(matches) > 1:
            raise StateError('Multiple project bindings; resolve explicitly')
        if matches:
            return matches[0]
        key = project_id(root)
        path = self.path(key, 'project')
        if path.exists():
            raise StateError('Project ID is already rebound elsewhere; use its explicit ID')
        data = {'project_root': canonical(root), 'source_root': canonical(source),
                'code_roots': [canonical(p) for p in codes]}
        record = write_record(path, data, 0, 'project')
        return {'project_id': key, 'revision': record['revision']}

    def put(self, project, kind, data, expected, run=None, key=None):
        if kind != 'project':
            self.get(project, 'project')
        return write_record(self.path(project, kind, run, key), data, expected, kind)

    def resume(self, project, run):
        p = self.get(project, 'project')
        r = self.get(project, 'run', run)
        key = r['data']['current_task']
        return {'project': p, 'run': r, 'current_task': self.get(project, 'task', run, key) if key else None,
                'notice': 'Read full task details and applicable architecture, review dependencies and inspect Git before editing; missing review fields do not mean reviewed.'}

    def check(self, project, run):
        current = self.resume(project, run)
        refs = set(current['run']['data']['authorization_sources'])
        if current['current_task']:
            refs.update(current['current_task']['data']['source_ids'])
        errors, checked, pending = [], set(), sorted(refs)
        while pending:
            key = pending.pop()
            if key in checked:
                continue
            checked.add(key)
            try:
                data = self.get(project, 'source', run, key)['data']
                if data['type'] == 'file':
                    actual = fingerprint(data['path'], data.get('start_line'), data.get('end_line'))
                    if actual['sha256'] != data['sha256']:
                        errors.append({'source': key, 'error': 'Source changed: reread by locator and reconcile'})
                else:
                    pending.extend(data['supersedes'])
                    if key in refs and data['status'] == 'superseded':
                        errors.append({'source': key, 'error': 'Direct reference is superseded; locate active confirmation'})
            except StateError as exc:
                errors.append({'source': key, 'error': str(exc)})
        return {'ok': not errors, 'checked_sources': sorted(checked), 'errors': errors,
                'notice': 'Source consistency only; dependency deliverables, scope, Git and acceptance require review.'}


def page_text(value, page=1, size=10000):
    if not 256 <= size <= 11000:
        raise StateError('page size must be between 256 and 11000 characters')
    content = json.dumps(value, ensure_ascii=False, indent=2)
    total = max(1, (len(content) + size - 1) // size)
    if not 1 <= page <= total:
        raise StateError(f'page must be between 1 and {total}')
    chunk = content[(page - 1) * size:page * size]
    return f'Page {page}/{total}; characters {(page - 1) * size + 1}-{min(page * size, len(content))}/{len(content)}; next_page={page + 1 if page < total else "none"}\n{chunk}\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', help='External state root; defaults to Codex user directory')
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('init', 'list', 'rebind', 'put', 'get', 'resume', 'check', 'fingerprint'):
        p = sub.add_parser(name)
        p.add_argument('--page', type=int, default=1)
        p.add_argument('--page-size', type=int, default=10000)
        if name in ('init', 'list', 'rebind'):
            p.add_argument('--project-root', required=True)
        if name == 'init':
            p.add_argument('--source-root', required=True)
            p.add_argument('--code-root', action='append', required=True)
        if name in ('rebind', 'put', 'get', 'resume', 'check'):
            p.add_argument('--project', required=True)
        if name in ('put', 'get', 'resume', 'check'):
            p.add_argument('--run', required=name in ('resume', 'check'))
        if name in ('put', 'get'):
            p.add_argument('--kind', choices=['project', 'run', 'task', 'source'], required=True)
            p.add_argument('--id')
        if name in ('put', 'rebind'):
            p.add_argument('--expected-revision', type=int, required=True)
        if name == 'put':
            p.add_argument('--input', required=True)
        if name == 'fingerprint':
            p.add_argument('--path', required=True)
            p.add_argument('--start', type=int)
            p.add_argument('--end', type=int)
    args = parser.parse_args(argv)
    store = Store(args.store)
    try:
        # Validate output options before performing a mutation.
        page_text({}, 1, args.page_size)
        if args.command in ('init', 'put', 'rebind') and args.page != 1:
            raise StateError('Mutation commands use page 1; use get for further pages')
        if args.command == 'init':
            result = store.init(args.project_root, args.source_root, args.code_root)
        elif args.command == 'list':
            result = store.matching(args.project_root)
        elif args.command == 'fingerprint':
            result = fingerprint(args.path, args.start, args.end)
        elif args.command == 'put':
            record = store.put(args.project, args.kind, read_json(args.input), args.expected_revision, args.run, args.id)
            result = {'revision': record['revision'], 'saved': True}
        elif args.command == 'get':
            result = store.get(args.project, args.kind, args.run, args.id)
        elif args.command == 'resume':
            result = store.resume(args.project, args.run)
        elif args.command == 'check':
            result = store.check(args.project, args.run)
        else:
            old = store.get(args.project, 'project')
            matches = store.matching(args.project_root)
            if any(item['project_id'] != args.project for item in matches):
                raise StateError('Destination already bound to another project')
            data = dict(old['data'], project_root=canonical(args.project_root))
            record = write_record(store.path(args.project, 'project'), data, args.expected_revision, 'project', allow_rebind=True)
            result = {'project_id': args.project, 'revision': record['revision'], 'notice': 'Review source_root, code_roots and source paths after rebind'}
        print(page_text(result, args.page, args.page_size), end='')
        return 2 if args.command == 'check' and not result['ok'] else 0
    except (StateError, OSError, UnicodeError) as exc:
        # Bound failure output as well; never dump input records or source content.
        message = str(exc)
        if len(message) > 3000:
            message = message[:3000] + ' [error details shortened]'
        print(f'ERROR: {message}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
