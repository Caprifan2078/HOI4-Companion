"""Pure integration checks: don't substitute a fixture for the pinned real Planner."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('atlas_bundle', Path(__file__).resolve().parents[1] / 'map-lab' / 'bundle-atlas.py')
bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)


class BundleTest(unittest.TestCase):
    def test_exact_anchor_preserves_source(self):
        raw = ('<!doctype html>' + bundle.ANCHOR + '<p>Keep this</p>').encode()
        original = bytes(raw)
        output = bundle.linked_planner(raw, hashlib.sha256(raw).hexdigest())
        self.assertEqual(raw, original)
        self.assertEqual(output.replace(bundle.LINK.encode(), b''), raw)
        self.assertEqual(output.count(bundle.LINK.encode()), 1)

    def test_rejects_hash_mismatch(self):
        with self.assertRaises(ValueError):
            bundle.linked_planner(bundle.ANCHOR.encode(), '0' * 64)

    def test_rejects_missing_duplicate_or_prelinked_anchor(self):
        for page in ('<h1>other</h1>', bundle.ANCHOR * 2, bundle.ANCHOR + bundle.LINK):
            raw = page.encode()
            with self.subTest(page=page), self.assertRaises(ValueError):
                bundle.linked_planner(raw, hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    unittest.main()
