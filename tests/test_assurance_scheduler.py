import tempfile
import unittest
from pathlib import Path
from imia.assurance_scheduler import AssuranceScheduler


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "jobs.db")
        self.s = AssuranceScheduler(self.path)

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def test_persistence_and_idempotency(self):
        self.s.enqueue("n:1", "n", 10)
        self.s.enqueue("n:1", "n", 10)
        with self.assertRaises(ValueError):
            self.s.enqueue("n:1", "other", 10)
        self.s.close()
        self.s = AssuranceScheduler(self.path)
        self.assertIsNone(self.s.claim(9))
        self.assertEqual(self.s.claim(10)["node"], "n")

    def test_expired_lease_fences_old_worker(self):
        self.s.enqueue("n:1", "n", 0)
        a = self.s.claim(0, 5)
        self.assertIsNone(self.s.claim(4))
        b = self.s.claim(5, 5)
        self.assertNotEqual(a["token"], b["token"])
        self.assertFalse(self.s.finish("n:1", a["token"], 6, "old"))
        self.assertTrue(self.s.finish("n:1", b["token"], 6, "new"))
        self.assertIsNone(self.s.claim(20))
        self.assertEqual(self.s.get("n:1")["attempts"], 2)

    def test_retry(self):
        self.s.enqueue("n:1", "n", 0)
        a = self.s.claim(0)
        self.assertTrue(self.s.retry("n:1", a["token"], 1, 20))
        self.assertIsNone(self.s.claim(19))
        self.assertIsNotNone(self.s.claim(20))

    def test_two_connections(self):
        other = AssuranceScheduler(self.path)
        try:
            self.s.enqueue("n:1", "n", 0)
            self.assertIsNotNone(other.claim(0))
            self.assertIsNone(self.s.claim(0))
        finally:
            other.close()
