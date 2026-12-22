import sqlite3
import unittest

from imia.dependency_assurance import dependency_report
from imia.automatic_invalidation import _deps
from imia.transactional_discharge import _schema


class DependencyAssuranceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        _schema(self.db)
        _deps(self.db)
        self.db.executemany("INSERT INTO formal_obligations VALUES (?,?,?)",
                            [("a", "OPEN", None), ("b", "DISCHARGED", None),
                             ("c", "OPEN", None)])
        self.db.executemany("INSERT INTO formal_dependencies VALUES (?,?)",
                            [("a", "b"), ("b", "c")])

    def test_transitive_blocker(self):
        r = dependency_report(self.db, "c")
        self.assertEqual(r["ancestors"], ["a", "b"])
        self.assertEqual(r["blockers"], ["a"])
        self.assertFalse(r["eligible"])

    def test_all_ancestors_discharged(self):
        self.db.execute("UPDATE formal_obligations SET state='DISCHARGED' WHERE id='a'")
        self.assertTrue(dependency_report(self.db, "c")["eligible"])

    def test_cycle_fails_closed(self):
        self.db.execute("INSERT INTO formal_dependencies VALUES ('c','a')")
        with self.assertRaises(ValueError):
            dependency_report(self.db, "c")

    def test_missing_parent(self):
        self.db.execute("INSERT INTO formal_dependencies VALUES ('missing','c')")
        self.assertIn("missing", dependency_report(self.db, "c")["blockers"])


if __name__ == "__main__":
    unittest.main()
