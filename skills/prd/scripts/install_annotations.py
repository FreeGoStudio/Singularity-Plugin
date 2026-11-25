"""Install the verified annotation runtime into an explicit prototype project."""
import argparse
import hashlib
import json
from pathlib import Path

def install(project, source=None):
    project = Path(project).resolve()
    if not any((project / name).is_file() for name in ('prototype.yaml', 'project.config.json')):
        raise ValueError('Select a prototype project with its existing protocol config')
    source = Path(source) if source else Path(__file__).resolve().parents[1] / 'assets/prototype-annotations'
    receipt = json.loads((source / 'source.json').read_text(encoding='utf-8'))
    destination = project / 'packages/prototype-annotations'
    files = {}
    for name, digest in receipt['sha256'].items():
        if Path(name).name != name:
            raise ValueError('Invalid release filename')
        content = (source / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError('Release digest mismatch')
        target = destination / name
        if target.exists() and target.read_bytes() != content:
            raise ValueError(f'Existing implementation differs: {target}; review before updating')
        files[target] = content
    destination.mkdir(parents=True, exist_ok=True)
    for target, content in files.items():
        target.write_bytes(content)
    (destination / 'source.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    return destination

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project')
    args = parser.parse_args()
    print(install(args.project))
