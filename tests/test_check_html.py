import tempfile
import unittest
from pathlib import Path
from tools.check_html import check


class HtmlCheckTests(unittest.TestCase):
    def validate(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.html"
            path.write_text(text, encoding="utf-8")
            return check(path)

    def test_valid(self):
        report = self.validate('<script>const a = 1;</script><script type="application/json">{"x":1}</script>')
        self.assertEqual(report["counts"]["javascript"], 1)
        self.assertEqual(report["counts"]["json"], 1)
        self.assertEqual(report["errors"], [])

    def test_invalid_js(self):
        self.assertTrue(self.validate("<script>const = ;</script>")["errors"])

    def test_invalid_json(self):
        self.assertTrue(self.validate('<script type="application/json">{bad}</script>')["errors"])

    def test_unclosed_and_missing(self):
        self.assertTrue(self.validate("<script>const a = 1;")["errors"])
        self.assertTrue(self.validate("<html>empty</html>")["errors"])

    def test_external_script(self):
        self.assertTrue(self.validate('<script src="remote.js"></script>')["errors"])

    def test_nonstandard_json_constants(self):
        for value in ('NaN', 'Infinity', '-Infinity'):
            with self.subTest(value=value):
                self.assertTrue(self.validate(f'<script type="application/json">{{"x":{value}}}</script>')["errors"])
        self.assertFalse(self.validate('<script type="application/json">{"x":"NaN","y":null}</script>')["errors"])

    def test_empty_external_script_attribute(self):
        for attr in ('src', 'src=""', 'src=" "'):
            with self.subTest(attr=attr):
                self.assertTrue(self.validate(f'<script {attr}>const a = 1;</script>')["errors"])

    def test_browser_classic_script_grammar(self):
        for source in ('return 1;', 'const awaitValue = await Promise.resolve(1);', 'import x from "./x.js";'):
            with self.subTest(source=source):
                self.assertTrue(self.validate(f'<script>{source}</script>')["errors"])
        self.assertFalse(self.validate('<script>var x=1; with ({x:2}) { x; }</script>')["errors"])
        self.assertFalse(self.validate('<script type="module">await Promise.resolve(1);</script>')["errors"])
        self.assertFalse(self.validate('<script>throw new Error("must not execute");</script>')["errors"])

    def test_legacy_javascript_types(self):
        for kind in ('application/x-ecmascript', 'application/x-javascript',
                     'text/javascript1.0', 'text/javascript1.1', 'text/javascript1.2',
                     'text/javascript1.3', 'text/javascript1.4', 'text/javascript1.5',
                     'text/jscript', 'text/livescript', 'text/x-ecmascript', 'TEXT/X-JAVASCRIPT'):
            with self.subTest(kind=kind):
                self.assertTrue(self.validate(f'<script type="{kind}">const = ;</script>')["errors"])
                report = self.validate(f'<script type="{kind}">let x=1;</script>')
                self.assertEqual(report['counts']['javascript'], 1)
                self.assertFalse(report['errors'])

    def test_duplicate_attributes_cannot_hide_active_script(self):
        report = self.validate('<script type="text/javascript" type="text/plain">const = ;</script>')
        self.assertTrue(report['errors'])
        self.assertEqual(report['counts']['javascript'], 1)

    def test_self_closing_script_rejected(self):
        report = self.validate('<script>let x=1;</script><script type="text/plain" />')
        self.assertTrue(report['errors'])

    def test_external_svg_script(self):
        for attr in ('href', 'xlink:href'):
            with self.subTest(attr=attr):
                self.assertTrue(self.validate(f'<svg><script {attr}="remote.js"></script></svg>')['errors'])

    def test_custom_data_type_and_empty_type(self):
        report = self.validate('<script type="text/plain">not JS</script><script type="">let a=1;</script>')
        self.assertFalse(report['errors'])
        self.assertEqual(report['counts'], {'javascript': 1, 'json': 0, 'other': 1})
