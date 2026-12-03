import tempfile
import unittest
from pathlib import Path
from tools.bundle import split, build


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'baseline.html'
        self.raw = ('\ufeff<!doctype html>\r\n<!-- <script>fake</script> -->\r\n'
                    '<div title="<script>">Привет</div><SCRIPT id="a" data-x=">">let a=1;\r\n</SCRIPT>'
                    '<script type="application/json">{"name":"测试"}</script>\r\n').encode()
        self.source.write_bytes(self.raw)
        self.workspace = self.root / 'workspace'
        self.output = self.root / 'out.html'

    def prepare(self):
        self.assertEqual(len(split(self.source, self.workspace)['scripts']), 2)

    def test_roundtrip(self):
        self.prepare()
        self.assertEqual(build(self.workspace, self.output)['changed'], [])
        self.assertEqual(self.output.read_bytes(), self.raw)
        with self.assertRaises(FileExistsError):
            build(self.workspace, self.output)

    def test_edits(self):
        self.prepare()
        (self.workspace / 'scripts/0000.part').write_bytes(b'let a=2;')
        with self.assertRaises(ValueError):
            build(self.workspace, self.output)
        self.assertEqual(build(self.workspace, self.output, True)['changed'], [0])
        self.assertIn(b'let a=2;', self.output.read_bytes())

    def test_boundary_injection(self):
        self.prepare()
        (self.workspace / 'scripts/0000.part').write_bytes(b'</script><script>')
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, True)
        self.assertFalse(self.output.exists())

    def test_shell_tampering(self):
        self.prepare()
        (self.workspace / 'shell/0000.part').write_bytes(b'')
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, True)

    def test_symlink(self):
        self.prepare()
        part = self.workspace / 'scripts/0000.part'
        part.unlink(); part.symlink_to(self.source)
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, True)

    def test_unclosed(self):
        self.source.write_bytes(b'<script>let a=1;')
        with self.assertRaises(ValueError):
            split(self.source, self.workspace)
        self.assertFalse(self.workspace.exists())

    def test_existing_workspace(self):
        self.prepare()
        with self.assertRaises(FileExistsError):
            split(self.source, self.workspace)
        self.assertTrue((self.workspace/'manifest.json').exists())
