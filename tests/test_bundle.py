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

    def test_pinned_edit(self):
        from tools.bundle import digest
        self.prepare()
        new = b'let a=2;'
        (self.workspace / 'scripts/0000.part').write_bytes(new)
        result = build(self.workspace, self.output, base=self.source, edits={0: digest(new)})
        self.assertEqual(result['changed'], [0])
        self.assertEqual(self.output.read_bytes(), self.raw.replace(b'let a=1;\r\n', new))

    def test_unapproved_edit_rejected(self):
        from tools.bundle import digest
        self.prepare()
        (self.workspace / 'scripts/0000.part').write_bytes(b'let a=2;')
        (self.workspace / 'scripts/0001.part').write_bytes(b'{}')
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, base=self.source, edits={0: digest(b'let a=2;')})
        self.assertFalse(self.output.exists())

    def test_wrong_digest_and_noop_rejected(self):
        from tools.bundle import digest
        self.prepare()
        for approved in ({0: digest(b'wrong')}, {2: digest(b'wrong')}, {0: digest(b'let a=1;\r\n')}):
            with self.subTest(approved=approved), self.assertRaises(ValueError):
                build(self.workspace, self.output, base=self.source, edits=approved)
        self.assertFalse(self.output.exists())

    def test_forged_manifest_rejected_against_base(self):
        import json
        from tools.bundle import digest
        self.prepare()
        part = self.workspace / 'shell/0000.part'
        altered = part.read_bytes().replace('Привет'.encode(), b'Changed')
        part.write_bytes(altered)
        p = self.workspace / 'manifest.json'
        manifest = json.loads(p.read_text())
        manifest['shells'][0] = digest(altered)
        p.write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, base=self.source, edits={})
        self.assertFalse(self.output.exists())

    def test_strict_options_require_base_and_no_blanket_permission(self):
        self.prepare()
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, edits={})
        with self.assertRaises(ValueError):
            build(self.workspace, self.output, True, base=self.source)
        self.assertFalse(self.output.exists())

    def test_duplicate_manifest_keys(self):
        self.prepare()
        p = self.workspace / 'manifest.json'
        p.write_text(p.read_text().replace('"schema": 1', '"schema": 0, "schema": 1'))
        with self.assertRaises(ValueError):
            build(self.workspace, self.output)
        self.assertFalse(self.output.exists())

    def test_wrong_manifest_types(self):
        import json
        self.prepare()
        p = self.workspace / 'manifest.json'
        manifest = json.loads(p.read_text())
        for patch in ({'schema': True}, {'source_bytes': True}, {'scripts': 1}, {'shells': 'abc'}):
            with self.subTest(patch=patch):
                p.write_text(json.dumps(dict(manifest, **patch)))
                with self.assertRaises(ValueError):
                    build(self.workspace, self.output, True)
        self.assertFalse(self.output.exists())

    def test_workspace_symlink(self):
        self.prepare()
        link = self.root / 'linked'
        link.symlink_to(self.workspace, target_is_directory=True)
        with self.assertRaises(ValueError):
            build(link, self.output)
        self.assertFalse(self.output.exists())
