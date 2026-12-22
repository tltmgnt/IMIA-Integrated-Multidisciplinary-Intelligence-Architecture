import unittest
from datetime import datetime, timezone, timedelta
from temporal_knowledge import Claim, replay, affected

T = datetime(2025, 1, 1, tzinfo=timezone.utc)
D = timedelta(days=1)

class Tests(unittest.TestCase):
    def test_replay(self):
        c = Claim("a", "claim", T, T+D, T+3*D)
        self.assertEqual(replay([c], T, T), ())
        self.assertEqual(replay([c], T, T+D), (c,))
        self.assertEqual(replay([c], T+3*D, T+D), ())
    def test_dependencies(self):
        a = Claim("a", "a", T, T)
        b = Claim("b", "b", T, T, dependencies=("a",))
        c = Claim("c", "c", T, T, dependencies=("b",))
        self.assertEqual(affected([a,b,c], "a"), {"b","c"})
    def test_invalid(self):
        with self.assertRaises(ValueError):
            Claim("a", "a", T, T, T)
        with self.assertRaises(ValueError):
            Claim("a", "a", T.replace(tzinfo=None), T)
