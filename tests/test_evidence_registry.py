import os
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from imia.evidence_registry import Experiment, Registry


class RegistryTests(unittest.TestCase):
    def test_persistence_and_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "evidence.sqlite")
            original = Experiment("a", "method", "v1", "input", "42", "finite")
            registry = Registry(path)
            registry.add(original)
            registry.close()
            registry = Registry(path)
            self.assertEqual(registry.get("a"), original)
            registry.add(replace(original, identifier="b", parent="a"))
            registry.add(replace(original, identifier="c", parent="a", output="43"))
            registry.add(replace(original, identifier="d", parent="a", version="v2"))
            self.assertEqual(registry.compare("a", "b"), "AGREEMENT")
            self.assertEqual(registry.compare("a", "c"), "DISAGREEMENT")
            self.assertEqual(registry.compare("a", "d"), "INCONCLUSIVE")
            registry.close()

    def test_duplicate_and_lineage(self):
        registry = Registry(":memory:")
        original = Experiment("a", "method", "v1", "input", "42", "finite")
        registry.add(original)
        with self.assertRaises(sqlite3.IntegrityError):
            registry.add(original)
        with self.assertRaises(sqlite3.IntegrityError):
            registry.add(replace(original, identifier="b", parent="missing"))
        with self.assertRaises(ValueError):
            registry.compare("a", "a")
        registry.close()


if __name__ == "__main__":
    unittest.main()
