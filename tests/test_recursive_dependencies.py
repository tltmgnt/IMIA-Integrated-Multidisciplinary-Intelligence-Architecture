import json
import unittest
from imia.recursive_dependencies import collect
from imia.lean_dependency_graph import SCHEMA


def provider(edges):
    def export(name):
        return json.dumps({"schema": SCHEMA, "declaration": name,
                           "dependencies": edges[name], "value_available": True})
    return export


class RecursiveCollectionTests(unittest.TestCase):
    def test_diamond(self):
        r = collect("a", provider({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}))
        self.assertTrue(r["payload"]["complete"])
        self.assertEqual(len(r["payload"]["declarations"]), 4)
        self.assertEqual(r["payload"]["proof_validity"], "NOT_ASSESSED")

    def test_cycle(self):
        r = collect("a", provider({"a": ["b"], "b": ["a"]}))
        self.assertFalse(r["payload"]["complete"])
        self.assertTrue(r["payload"]["graph"]["cycles"])

    def test_missing(self):
        r = collect("a", provider({"a": ["b"]}))
        self.assertFalse(r["payload"]["complete"])
        self.assertEqual(r["payload"]["failures"][0]["name"], "b")

    def test_limit(self):
        r = collect("a", provider({"a": ["b"], "b": []}), max_nodes=1)
        self.assertFalse(r["payload"]["complete"])
        self.assertEqual(r["payload"]["unprocessed"], ["b"])

    def test_identity(self):
        r = collect("a", lambda _: provider({"b": []})("b"))
        self.assertFalse(r["payload"]["complete"])
        self.assertIn("identity", r["payload"]["failures"][0]["error"])

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            collect("a", provider({}), max_nodes=0)
