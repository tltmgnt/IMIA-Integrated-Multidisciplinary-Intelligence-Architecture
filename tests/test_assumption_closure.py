import unittest
from imia.assumption_closure import Assumption, check_closure

class ClosureTests(unittest.TestCase):
    def test_diamond(self):
        nodes = (Assumption("a", ("b", "c")), Assumption("b", ("d",)),
                 Assumption("c", ("d",)), Assumption("d"))
        result = check_closure(("a",), nodes, frozenset("abcd"))
        self.assertTrue(result.accepted)
        self.assertEqual(result.reachable, tuple("abcd"))
    def test_missing(self):
        result = check_closure(("a",), (Assumption("a", ("b",)),), frozenset("ab"))
        self.assertFalse(result.accepted)
        self.assertIn("missing: b", result.errors)
    def test_cycle(self):
        result = check_closure(("a",), (Assumption("a", ("b",)), Assumption("b", ("a",))), frozenset("ab"))
        self.assertFalse(result.accepted)
        self.assertIn("cycle: a", result.errors)
    def test_untrusted(self):
        result = check_closure(("a",), (Assumption("a", ("b",)), Assumption("b")), frozenset("a"))
        self.assertIn("untrusted: b", result.errors)
    def test_duplicate_and_empty_roots(self):
        result = check_closure((), (Assumption("a"), Assumption("a")), frozenset("a"))
        self.assertFalse(result.accepted)
        self.assertIn("duplicate: a", result.errors)
        self.assertIn("missing roots", result.errors)
    def test_long_chain(self):
        ids = tuple(str(i) for i in range(1500))
        nodes = tuple(Assumption(x, (ids[i+1],) if i+1 < len(ids) else ()) for i, x in enumerate(ids))
        self.assertTrue(check_closure((ids[0],), nodes, frozenset(ids)).accepted)
