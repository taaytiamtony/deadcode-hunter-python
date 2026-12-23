from pathlib import Path
import tempfile
import unittest
from hunter import scan

class Tests(unittest.TestCase):
    def test_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'lib.py'
            src="raise SystemExit()\ndef live(): pass\nclass Lost:\n    pass\n@route\ndef hooked(): pass"
            f.write_text(src)
            (Path(d)/'main.py').write_text('from lib import live as run\nrun()')
            report=scan(d)
            self.assertEqual([x['name'] for x in report['candidates']],['Lost'])
            self.assertIn('class Lost',report['candidates'][0]['preview'])
            self.assertEqual(f.read_text(),src)
    def test_errors(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'bad.py').write_text('def bad(')
            self.assertEqual(len(scan(d)['errors']),1)
    def test_imports(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'lib.py').write_text('from sys import path as p\nimport json, os\nprint(os.name)\n__all__=["p"]')
            (root/'__init__.py').write_text('import exposed')
            (root/'dist').mkdir()
            (root/'dist'/'copy.py').write_text('import ignored')
            (root/'link.py').symlink_to(root/'lib.py')
            self.assertFalse(scan(d)['candidates'])
            report=scan(d,imports=True)
            self.assertEqual(report['files'],2)
            self.assertEqual([x['name'] for x in report['candidates']],['json'])
unittest.main()
