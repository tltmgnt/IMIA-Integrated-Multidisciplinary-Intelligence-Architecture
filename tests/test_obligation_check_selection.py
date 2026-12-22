import unittest
from imia.proof_obligations import Obligation, State
from imia.lemma_review import Review
from imia.rh_ledger_evidence import SERIES_STATEMENT
from imia.unified_evidence_registry import SERIES_CHECK
from imia.obligation_check_selection import Requirement, select, run


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.items = [Obligation("a", "rh", "Review bound", "a"*64),
                      Obligation("b", "rh", "Review extension", "a"*64,
                                 dependencies=("a",), state=State.REVIEW_REQUIRED)]
        self.candidates = [Review("c", "rh", SERIES_STATEMENT, "root")]
        self.manifest = {"check": SERIES_CHECK, "candidate_id": "c", "k": 2, "n": 5}
        self.req = {"a": Requirement(SERIES_CHECK, SERIES_STATEMENT)}

    def test_selected_and_unassigned(self):
        report = run(self.items, self.candidates, self.req, [self.manifest])
        self.assertEqual(report["selection"][0]["disposition"], "SELECTED")
        self.assertEqual(report["selection"][1]["disposition"], "NO_REQUIREMENT")
        rows = report["orchestration"]["results"]
        self.assertTrue(rows[0]["replay"]["matches"])
        self.assertEqual(rows[1]["blocked_by"], ["a"])
        self.assertEqual(self.items[0].state, State.OPEN)
        self.assertEqual(report["proof_validity"], "NOT_ASSESSED")

    def test_ambiguous_does_not_run(self):
        report = run(self.items, self.candidates, self.req,
                     [self.manifest, dict(self.manifest, n=6)])
        self.assertEqual(report["selection"][0]["disposition"], "AMBIGUOUS")
        self.assertEqual(report["orchestration"]["results"][0]["disposition"], "NO_CHECK_ASSIGNED")

    def test_wrong_statement_and_problem(self):
        req = {"a": Requirement(SERIES_CHECK, "different")}
        _, decisions = select(self.items, self.candidates, req, [self.manifest])
        self.assertEqual(decisions[0]["disposition"], "NO_MATCH")
        other = [Review("c", "other", SERIES_STATEMENT, "root")]
        _, decisions = select(self.items, other, self.req, [self.manifest])
        self.assertEqual(decisions[0]["disposition"], "NO_MATCH")

    def test_unknown_and_duplicate(self):
        with self.assertRaises(ValueError):
            select(self.items, self.candidates * 2, self.req, [self.manifest])
        with self.assertRaises(ValueError):
            select(self.items, self.candidates, {"unknown": self.req["a"]}, [])
        with self.assertRaises(ValueError):
            select(self.items, self.candidates, self.req, [dict(self.manifest, candidate_id="missing")])
        with self.assertRaises(ValueError):
            select(self.items, self.candidates, {"a": Requirement("unknown", "x")}, [])

    def test_invalid_selected_manifest_rejected(self):
        with self.assertRaises(ValueError):
            run(self.items, self.candidates, self.req, [dict(self.manifest, extra=1)])
