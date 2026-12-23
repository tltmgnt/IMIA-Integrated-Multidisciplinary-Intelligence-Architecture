import unittest
from imia.autonomous_scientific_theory_revision import (
    AutonomousScientificTheoryRevision, TheoryRevisionError
)
NOW="2026-12-22T12:00:00Z"

def theory(rev="1"):
    return {"schema":"imia.scientific-theory/1.0","theory_id":"T1","revision":rev,
      "name":"Candidate theory","description":"A test theory","explanatory_claim_ids":["C1"],
      "assumptions":["A1"],"created_at":NOW}

def evidence(eid="E1",status="VERIFIED"):
    return {"schema":"imia.verified-evidence/1.0","evidence_id":eid,
      "source_ref":"doi:10.example/source","provenance":"source extraction and review record",
      "observed_at":NOW,"recorded_at":NOW,"verification_status":status,
      "supports_claim_ids":["C1"]}

class TheoryRevisionTests(unittest.TestCase):
    def setUp(self):
        self.engine=AutonomousScientificTheoryRevision()
        self.engine.register_theory(theory())
        self.engine.register_theory({**theory(),"theory_id":"T2","name":"Alternative"})
        self.engine.register_evidence(evidence())
        self.engine.register_evidence(evidence("E2"))
        self.engine.register_evidence(evidence("EU","UNVERIFIED"))
    def tearDown(self): self.engine.close()
    def evaluate(self,tid="T1",rev="1",ids=None,limitations=None,conflicts=None):
        return self.engine.record_evaluation(theory_id=tid,revision=rev,
          evidence_ids=ids or ["E1"],explanatory_coverage={"C1":True,"C2":False},
          unresolved_conflict_ids=conflicts or [],limitations=limitations or [],
          evaluator="reviewer",evaluated_at=NOW,assessment_basis="pre-registered evidence rubric")
    def test_register_theory(self):
        self.assertTrue(self.engine.register_theory({**theory("2")})["registered"])
    def test_theory_revision_immutable(self):
        with self.assertRaises(TheoryRevisionError):
            self.engine.register_theory({**theory(),"description":"changed"})
    def test_bad_theory_schema(self):
        with self.assertRaises(TheoryRevisionError): self.engine.register_theory({})
    def test_register_evidence(self):
        self.assertTrue(self.engine.register_evidence(evidence("E3"))["registered"])
    def test_evidence_identity_immutable(self):
        with self.assertRaises(TheoryRevisionError):
            self.engine.register_evidence({**evidence(),"provenance":"altered"})
    def test_bad_evidence_status(self):
        with self.assertRaises(TheoryRevisionError):
            self.engine.register_evidence(evidence("E4","TRUSTED"))
    def test_evaluation_requires_known_theory(self):
        with self.assertRaises(TheoryRevisionError): self.evaluate("missing")
    def test_evaluation_requires_evidence(self):
        with self.assertRaises(TheoryRevisionError): self.evaluate(ids=[])
    def test_evaluation_requires_coverage(self):
        with self.assertRaises(TheoryRevisionError):
            self.engine.record_evaluation(theory_id="T1",revision="1",evidence_ids=["E1"],
              explanatory_coverage={},unresolved_conflict_ids=[],limitations=[],
              evaluator="x",evaluated_at=NOW,assessment_basis="basis")
    def test_evaluation_captures_evidence_digest(self):
        result=self.evaluate()
        self.assertEqual(result["evidence"][0]["evidence_id"],"E1")
        self.assertTrue(result["evidence"][0]["digest"])
    def test_compare_no_automatic_winner(self):
        a=self.evaluate(); b=self.evaluate("T2")
        result=self.engine.compare_theories([a["evaluation_id"],b["evaluation_id"]])
        self.assertEqual(result["selection"],"NO_AUTOMATIC_WINNER")
        self.assertEqual(len(result["admissible_evaluation_ids"]),2)
    def test_compare_requires_two_distinct_evaluations(self):
        a=self.evaluate()
        with self.assertRaises(TheoryRevisionError):
            self.engine.compare_theories([a["evaluation_id"],a["evaluation_id"]])
    def test_unverified_evidence_blocks_admissibility(self):
        a=self.evaluate(ids=["EU"]); b=self.evaluate("T2")
        result=self.engine.compare_theories([a["evaluation_id"],b["evaluation_id"]])
        self.assertNotIn(a["evaluation_id"],result["admissible_evaluation_ids"])
    def test_limitations_block_admissibility(self):
        a=self.evaluate(limitations=["coverage incomplete"]); b=self.evaluate("T2")
        result=self.engine.compare_theories([a["evaluation_id"],b["evaluation_id"]])
        self.assertNotIn(a["evaluation_id"],result["admissible_evaluation_ids"])
    def test_unresolved_conflict_retained(self):
        a=self.evaluate(conflicts=["X-1"])
        self.assertEqual(a["unresolved_conflict_ids"],["X-1"])
    def test_revision_proposal_is_not_adopted(self):
        a=self.evaluate()
        proposal=self.engine.propose_revision(theory_id="T1",from_revision="1",
          proposed_revision="2",source_evaluation_ids=[a["evaluation_id"]],
          change_description="Narrow the boundary conditions",
          rationale="Evidence E1 does not support the unrestricted form.",
          evidence_ids=["E1"],affected_claim_ids=["C1"],conflict_ids=["X-1"],
          proposer="researcher",proposed_at=NOW)
        self.assertEqual(proposal["status"],"PROPOSED_NOT_ADOPTED")
        self.assertFalse(proposal["adoption_authorized"])
    def test_proposal_requires_evaluation_of_exact_revision(self):
        a=self.evaluate("T2")
        with self.assertRaises(TheoryRevisionError):
            self.engine.propose_revision(theory_id="T1",from_revision="1",
              proposed_revision="2",source_evaluation_ids=[a["evaluation_id"]],
              change_description="change",rationale="reason",evidence_ids=["E1"],
              affected_claim_ids=[],conflict_ids=[],proposer="x",proposed_at=NOW)
    def test_proposal_requires_evidence(self):
        a=self.evaluate()
        with self.assertRaises(TheoryRevisionError):
            self.engine.propose_revision(theory_id="T1",from_revision="1",
              proposed_revision="2",source_evaluation_ids=[a["evaluation_id"]],
              change_description="change",rationale="reason",evidence_ids=[],
              affected_claim_ids=[],conflict_ids=[],proposer="x",proposed_at=NOW)
    def test_proposal_does_not_replace_source_theory(self):
        a=self.evaluate()
        self.engine.propose_revision(theory_id="T1",from_revision="1",
          proposed_revision="2",source_evaluation_ids=[a["evaluation_id"]],
          change_description="change",rationale="reason",evidence_ids=["E1"],
          affected_claim_ids=["C1"],conflict_ids=[],proposer="x",proposed_at=NOW)
        self.assertIsNotNone(self.engine.db.execute(
          "SELECT 1 FROM theories WHERE theory_id='T1' AND revision='1'").fetchone())
        self.assertIsNone(self.engine.db.execute(
          "SELECT 1 FROM theories WHERE theory_id='T1' AND revision='2'").fetchone())
    def test_append_only_ledger(self):
        self.evaluate()
        self.assertTrue(self.engine.verify_event_ledger()["valid"])
    def test_naive_timestamp_rejected(self):
        with self.assertRaises(TheoryRevisionError):
            self.engine.register_theory({**theory("3"),"created_at":"2026-12-22T12:00:00"})

if __name__=="__main__": unittest.main()
