import json
import unittest
from imia.lean_dependency_graph import parse_export, analyze_graph, Declaration, SCHEMA

class DependencyGraphTests(unittest.TestCase):
    def test_parse(self):
        obj = dict(schema=SCHEMA, declaration="T", dependencies=["B", "A"], value_available=True)
        self.assertEqual(parse_export(json.dumps(obj)), Declaration("T", ("A", "B"), True))
        obj["dependencies"] = ["A", "A"]
        with self.assertRaises(ValueError):
            parse_export(json.dumps(obj))

    def test_closure(self):
        nodes = (Declaration("T", ("A", "B"), True),
                 Declaration("A", ("B",), True), Declaration("B", (), False))
        result = analyze_graph("T", nodes)
        self.assertEqual(result.reachable, ("A", "B", "T"))
        self.assertEqual(result.unresolved, ())
        self.assertEqual(result.cycles, ())
        self.assertEqual(result.value_unavailable, ("B",))

    def test_missing_cycle_and_duplicate(self):
        nodes = (Declaration("T", ("A", "missing"), True),
                 Declaration("A", ("T",), True), Declaration("A", ("T",), True))
        result = analyze_graph("T", nodes)
        self.assertEqual(result.unresolved, ("missing",))
        self.assertEqual(result.cycles, ("T",))
        self.assertTrue(result.errors)

    def test_missing_root(self):
        self.assertEqual(analyze_graph("T", ()).unresolved, ("T",))

    def test_deep_chain(self):
        nodes = tuple(Declaration(str(i), (str(i+1),), True) for i in range(1500))
        self.assertEqual(analyze_graph("0", nodes).unresolved, ("1500",))

    def test_bad_schema(self):
        with self.assertRaises(ValueError):
            parse_export('{"schema":"unknown"}')
