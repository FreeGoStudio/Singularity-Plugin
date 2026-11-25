import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('install_annotations',ROOT/'skills/prd/scripts/install_annotations.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)

class AnnotationInstallTests(unittest.TestCase):
    def test_verified_release_installs_idempotently_and_preserves_local_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(ValueError): installer.install(root)
            (root/'prototype.yaml').write_text('schema_version: 1',encoding='utf-8')
            target=installer.install(root)
            receipt=json.loads((target/'source.json').read_text(encoding='utf-8'))
            self.assertEqual(len(receipt['commit']),40)
            installer.install(root)
            (target/'core.mjs').write_text('// local change',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'differs'): installer.install(root)
            self.assertEqual((target/'core.mjs').read_text(encoding='utf-8'),'// local change')

if __name__=='__main__': unittest.main()
