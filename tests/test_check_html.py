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
