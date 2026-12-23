import unittest
from imia.governed_agenda import Agenda, Candidate


class AgendaTests(unittest.TestCase):
    def setUp(self):
        self.agenda = Agenda(1)
        self.c = Candidate("c", "bounded observation", "finite")

    def test_scope_and_assurance(self):
        self.assertEqual(self.agenda.evaluate(self.c, lambda c: {
            "scope": c.scope, "outcome": "SUPPORTED"}), "SUPPORTED")
        self.assertEqual(self.agenda.events[-1]["assurance"], "BLOCKED")

    def test_duplicate_and_budget(self):
        probe = lambda c: {"scope": c.scope, "outcome": "INCONCLUSIVE"}
        self.agenda.evaluate(self.c, probe)
        self.assertEqual(self.agenda.evaluate(self.c, probe), "DUPLICATE")
        self.assertEqual(self.agenda.evaluate(Candidate("d", "s", "finite"), probe), "BUDGET_STOP")
        self.assertEqual(self.agenda.spent, 1)

    def test_scope_mismatch(self):
        self.assertEqual(self.agenda.evaluate(self.c, lambda c: {
            "scope": "unbounded", "outcome": "SUPPORTED"}), "SCOPE_REJECTED")

    def test_no_theorem_promotion(self):
        self.assertEqual(self.agenda.evaluate(self.c, lambda c: {
            "scope": c.scope, "outcome": "VALIDATED"}), "INVALID_RESULT")


if __name__ == "__main__":
    unittest.main()
