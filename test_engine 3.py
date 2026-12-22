import unittest, tempfile, os
from engine import Store

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Store(os.path.join(self.tmp.name,"test.db"))
    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()
    def test_replay(self):
        self.s.append("a","original","2025-01-01T00:00:00Z","2025-01-02T00:00:00Z")
        self.s.append("a","revised","2025-01-01T00:00:00Z","2025-02-01T00:00:00Z")
        self.assertEqual(self.s.replay("2025-01-03T00:00:00Z","2025-01-04T00:00:00Z")["a"]["statement"],"original")
        self.assertEqual(self.s.replay("2025-01-03T00:00:00Z","2025-02-02T00:00:00Z")["a"]["statement"],"revised")
    def test_dependencies(self):
        t="2025-01-01T00:00:00Z"
        for i,d in [("a",()),("b",("a",)),("c",("b",))]:
            self.s.append(i,i,t,t,dependencies=d)
        self.assertEqual(self.s.affected("a",t,t),["b","c"])
    def test_interval(self):
        with self.assertRaises(ValueError):
            self.s.append("a","x","2025-01-02T00:00:00Z","2025-01-02T00:00:00Z","2025-01-01T00:00:00Z")
    def test_persistence(self):
        t="2025-01-01T00:00:00Z"
        self.s.append("a","x",t,t)
        other=Store(os.path.join(self.tmp.name,"test.db"))
        self.assertIn("a",other.replay(t,t))
        other.close()
    def test_timezone(self):
        with self.assertRaises(ValueError):
            self.s.append("a","x","2025-01-01","2025-01-01")
if __name__=="__main__":
    unittest.main()
