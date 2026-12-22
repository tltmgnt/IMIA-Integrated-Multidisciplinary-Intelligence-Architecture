import unittest
from imia.knowledge_state import KnowledgeStateEngine, KnowledgeStateError


class KnowledgeStateTests(unittest.TestCase):
    def setUp(self):
        self.engine = KnowledgeStateEngine()

    def tearDown(self):
        self.engine.close()

    def test_dependency_cycle_rejected(self):
        for node, kind in [("e","EVIDENCE"),("h","HYPOTHESIS"),("c","CLAIM")]:
            self.engine.register_node(node,kind)
        self.engine.add_dependency("e","h")
        self.engine.add_dependency("h","c")
        with self.assertRaises(KnowledgeStateError):
            self.engine.add_dependency("c","e")

    def test_evidence_change_marks_downstream_claim_stale(self):
        self.engine.register_node("e","EVIDENCE")
        self.engine.register_node("h","HYPOTHESIS")
        self.engine.register_node("c","CLAIM")
        self.engine.add_dependency("e","h")
        self.engine.add_dependency("h","c")
        result=self.engine.record_evidence_change("e","a"*64,"source version changed")
        self.assertEqual(result["affected_claims"],["c"])
        self.assertEqual(self.engine.claim("c")["state"],"STALE")

    def test_validated_requires_governance_callback(self):
        self.engine.register_node("c","CLAIM")
        self.engine.transition_claim("c","UNDER_REVIEW",actor="reviewer",rationale="review")
        self.engine.transition_claim("c","REPRODUCED",actor="reviewer",rationale="reproduced")
        with self.assertRaises(PermissionError):
            self.engine.transition_claim("c","VALIDATED",actor="reviewer",rationale="approve")

    def test_validated_requires_accepted_matching_receipt(self):
        callback=lambda request, supplied: {"status":"ACCEPTED","receipt_id":"r1",
                                             "claim_id":request["claim_id"],
                                             "to_state":request["to_state"]}
        engine=KnowledgeStateEngine(governance_callback=callback)
        try:
            engine.register_node("c","CLAIM")
            engine.transition_claim("c","UNDER_REVIEW",actor="a",rationale="review")
            engine.transition_claim("c","REPRODUCED",actor="a",rationale="replication")
            event=engine.transition_claim("c","VALIDATED",actor="a",rationale="authorized")
            self.assertEqual(event["to_state"],"VALIDATED")
        finally:
            engine.close()

    def test_stale_claim_cannot_be_validated(self):
        engine=KnowledgeStateEngine(governance_callback=lambda req,rec: {
            "status":"ACCEPTED","receipt_id":"r","claim_id":req["claim_id"],
            "to_state":req["to_state"]})
        try:
            engine.register_node("e","EVIDENCE")
            engine.register_node("c","CLAIM")
            engine.add_dependency("e","c")
            engine.transition_claim("c","UNDER_REVIEW",actor="a",rationale="review")
            engine.transition_claim("c","REPRODUCED",actor="a",rationale="replicated")
            engine.record_evidence_change("e","b"*64,"evidence updated")
            with self.assertRaises(KnowledgeStateError):
                engine.transition_claim("c","VALIDATED",actor="a",rationale="approve")
        finally:
            engine.close()

    def test_snapshot_and_hash_chain_verify(self):
        self.engine.register_node("c","CLAIM",{"statement":"example"})
        snap=self.engine.snapshot()
        self.assertTrue(self.engine.verify_snapshot(snap["snapshot_id"])["valid"])
        self.assertTrue(self.engine.verify_ledger()["valid"])

    def test_unknown_dependency_rejected(self):
        self.engine.register_node("c","CLAIM")
        with self.assertRaises(KnowledgeStateError):
            self.engine.add_dependency("missing","c")

    def test_invalid_state_transition_rejected(self):
        self.engine.register_node("c","CLAIM")
        with self.assertRaises(KnowledgeStateError):
            self.engine.transition_claim("c","VALIDATED",actor="a",rationale="skip review")


if __name__ == "__main__":
    unittest.main()
