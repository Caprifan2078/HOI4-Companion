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
