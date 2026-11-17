"""Check the pinned migration inventory and local skill links (stdlib only)."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    # Text normalization tolerates Git's configured Windows checkout newlines.
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, help='Optional source checkout for full inventory verification')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'docs/migration-manifest.json').read_text(encoding='utf-8'))
    sources = set()
    for entry in manifest['files']:
        assert entry['source'] not in sources, f"Duplicate source: {entry['source']}"
        sources.add(entry['source'])
        assert entry['reason'], f"Missing disposition reason: {entry['source']}"
        assert entry['status'] in {'copied', 'adapted', 'superseded', 'excluded'}
        for target in entry['targets']:
            path = ROOT / target['path']
            assert path.is_file(), f'Missing target: {path}'
            assert digest(path) == target['sha256_lf'], f'Target changed; review migration record: {path}'
        if entry['status'] == 'copied':
            assert len(entry['targets']) == 1
            assert entry['source_sha256_lf'] == entry['targets'][0]['sha256_lf'], entry['source']
        if args.source:
            assert digest(args.source / entry['source']) == entry['source_sha256_lf'], entry['source']
    if args.source:
        revision = subprocess.check_output(['git', '-C', str(args.source), 'rev-parse', 'HEAD'], text=True).strip()
        assert revision == manifest['source_commit'], 'Source revision changed.'
        tracked = set(subprocess.check_output(['git', '-C', str(args.source), 'ls-files'], text=True).splitlines())
        assert tracked == sources, f'Incomplete source inventory: {tracked ^ sources}'
    links = 0
    for path in (ROOT / 'skills').rglob('*.md'):
        for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
            target = target.split('#')[0]
            if target and '://' not in target:
                assert (path.parent / target).is_file(), f'{path}: missing {target}'
                links += 1
    print(f'PASS: {len(sources)} source dispositions, target hashes, {links} local skill links')


if __name__ == '__main__':
    main()
