"""Package an immutable release of the canonical workbench addon, never service code."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

FILES = ['core.mjs', 'browser.mjs', 'load.mjs', 'storybook-preview.mjs', 'storybook-manager.mjs', 'storybook-docs.mjs']

def sync(source, destination):
    source = Path(source).resolve()
    relative = 'platform/templates/prototype/packages/prototype-annotations'
    commit = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--', relative], text=True).strip():
        raise ValueError('Commit and verify the canonical addon before packaging')
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name in FILES:
        content = (source / relative / name).read_bytes()
        (destination / name).write_bytes(content)
        hashes[name] = hashlib.sha256(content).hexdigest()
    (destination / 'source.json').write_text(json.dumps({'sourceRepository': 'ai-native-workbench', 'sourcePath': relative, 'commit': commit, 'sha256': hashes}, indent=2)+'\n', encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    args = parser.parse_args()
    sync(args.source, Path(__file__).resolve().parents[1] / 'skills/prd/assets/prototype-annotations')
