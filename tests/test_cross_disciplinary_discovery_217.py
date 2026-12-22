import unittest
from dataclasses import replace

from imia.scientific_gap_intake_216 import register_gap
from imia.cross_disciplinary_discovery_217 import (
    describe_gap, discover_connection, rank_connections, validate_connection_report,
)


def gap(gap_id, domain, discipline):
    return register_gap(
        gap_id=gap_id, domain_id=domain, discipline_id=discipline,
        title="Candidate research gap",
        gap_statement="A mechanism is insufficiently characterized.",
        research_question="Under which conditions does the mechanism occur?",
        significance=3, uncertainty=4, evidence_gap=4, tractability=3,
        feasibility=3, urgency=2, evidence_refs=("review:pending",),
        assumptions=("measurement-model:assumed",), blockers=("review-pending",),
    )


def connection(state="CANDIDATE", risks=("transfer-validity-unresolved",), cid="link-001", receipts=()):
    left = describe_gap(gap("gap-life", "life_sciences", "genetics"),
                        shared_structures=("feedback-network", "threshold"),
                        candidate_mechanisms=("positive-feedback",), methods=("perturbation",),
                        variables=("concentration", "time"))
    right = describe_gap(gap("gap-engineering", "engineering_sciences", "control_engineering"),
                         shared_structures=("feedback-network", "threshold"),
                         candidate_mechanisms=("positive-feedback",), methods=("perturbation",),
                         variables=("concentration", "time"))
    return discover_connection(
        left, right, connection_id=cid,
        candidate_transfer_question="Does the control-theoretic feedback model predict the biological response?",
        falsifiable_prediction="If the mapped feedback gain exceeds the preregistered threshold, response amplitude will increase.",
        transfer_assumptions=("mapping-preserves-causality",),
        evidence_refs=("source:to-be-reviewed",),
        unresolved_risks=risks, state=state, review_receipts=receipts,
    )


class CrossDisciplinaryDiscoveryTests(unittest.TestCase):
    def test_creates_cross_domain_candidate(self):
        item = connection()
        self.assertEqual(item.left_domain_id, "life_sciences")
        self.assertEqual(item.right_domain_id, "engineering_sciences")

    def test_same_domain_rejected(self):
        left = describe_gap(gap("gap-a", "life_sciences", "genetics"),
                            shared_structures=("network",), candidate_mechanisms=("feedback",),
                            methods=("perturbation",), variables=("time",))
        right = describe_gap(gap("gap-b", "life_sciences", "cell_biology"),
                             shared_structures=("network",), candidate_mechanisms=("feedback",),
                             methods=("perturbation",), variables=("time",))
        with self.assertRaises(ValueError):
            discover_connection(left, right, connection_id="link-same",
                candidate_transfer_question="Question?", falsifiable_prediction="Prediction?",
                transfer_assumptions=("mapping-assumption",), evidence_refs=("ref:one",),
                unresolved_risks=("risk:one",))

    def test_self_connection_rejected(self):
        left = describe_gap(gap("gap-one", "life_sciences", "genetics"),
                            shared_structures=("network",), candidate_mechanisms=("feedback",),
                            methods=("perturbation",), variables=("time",))
        with self.assertRaises(ValueError):
            discover_connection(left, left, connection_id="link-self",
                candidate_transfer_question="Question?", falsifiable_prediction="Prediction?",
                transfer_assumptions=("mapping-assumption",), evidence_refs=("ref:one",),
                unresolved_risks=("risk:one",))

    def test_descriptor_sets_normalized(self):
        item = connection()
        self.assertEqual(item.overlap_by_dimension[0][1], 1.0)

    def test_partial_overlap_is_less_than_full(self):
        left = describe_gap(gap("gap-a", "life_sciences", "genetics"),
                            shared_structures=("network", "threshold"), candidate_mechanisms=("feedback",),
                            methods=("perturbation",), variables=("time",))
        right = describe_gap(gap("gap-b", "engineering_sciences", "control_engineering"),
                             shared_structures=("network",), candidate_mechanisms=("feedback",),
                             methods=("perturbation",), variables=("time",))
        item = discover_connection(left, right, connection_id="link-partial",
            candidate_transfer_question="Question?", falsifiable_prediction="Prediction?",
            transfer_assumptions=("mapping-assumption",), evidence_refs=("ref:one",),
            unresolved_risks=("risk:one",))
        self.assertLess(item.connection_score, 100)

    def test_forged_descriptor_domain_rejected(self):
        left = describe_gap(gap("gap-a", "life_sciences", "genetics"),
                            shared_structures=("network",), candidate_mechanisms=("feedback",),
                            methods=("perturbation",), variables=("time",))
        with self.assertRaises(ValueError):
            replace(left, domain_id="alchemy").validate()

    def test_empty_descriptor_rejected(self):
        with self.assertRaises(ValueError):
            describe_gap(gap("gap-a", "life_sciences", "genetics"),
                         shared_structures=(), candidate_mechanisms=("feedback",),
                         methods=("perturbation",), variables=("time",))

    def test_evidence_reference_required(self):
        left = describe_gap(gap("gap-a", "life_sciences", "genetics"),
                            shared_structures=("network",), candidate_mechanisms=("feedback",),
                            methods=("perturbation",), variables=("time",))
        right = describe_gap(gap("gap-b", "engineering_sciences", "control_engineering"),
                             shared_structures=("network",), candidate_mechanisms=("feedback",),
                             methods=("perturbation",), variables=("time",))
        with self.assertRaises(ValueError):
            discover_connection(left, right, connection_id="link-no-ref",
                candidate_transfer_question="Question?", falsifiable_prediction="Prediction?",
                transfer_assumptions=("mapping-assumption",), evidence_refs=(),
                unresolved_risks=("risk:one",))

    def test_candidate_not_experiment_eligible(self):
        self.assertFalse(connection().eligible_for_experiment_design)

    def test_unresolved_risk_blocks_experiment_design(self):
        item = connection(state="SUPPORTED_FOR_TESTING")
        self.assertFalse(item.eligible_for_experiment_design)

    def test_supported_without_risks_can_be_eligible(self):
        item = connection(state="SUPPORTED_FOR_TESTING", risks=(),
                          receipts=("university_a:review-001", "institute_b:review-002"))
        self.assertTrue(item.eligible_for_experiment_design)

    def test_supported_state_requires_distinct_organization_receipts(self):
        with self.assertRaises(ValueError):
            connection(state="SUPPORTED_FOR_TESTING", risks=(),
                       receipts=("university_a:review-001", "university_a:review-002"))

    def test_digest_detects_tampering(self):
        item = connection()
        with self.assertRaises(ValueError):
            replace(item, connection_score=0).validate()

    def test_rank_deterministic(self):
        first = connection(cid="link-z")
        second = connection(cid="link-a")
        report = rank_connections((first, second))
        self.assertEqual([x["connection_id"] for x in report["ranking"]],
                         ["link-a", "link-z"])

    def test_duplicate_ids_rejected(self):
        item = connection()
        with self.assertRaises(ValueError):
            rank_connections((item, item))

    def test_report_states_no_discovery(self):
        report = rank_connections((connection(),))
        self.assertFalse(report["research_executed"])
        self.assertFalse(report["transferability_established"])
        self.assertFalse(report["scientific_discovery_claimed"])

    def test_report_invariants(self):
        self.assertTrue(validate_connection_report(rank_connections((connection(),))))

    def test_report_tampering_rejected(self):
        report = rank_connections((connection(),))
        report["scientific_discovery_claimed"] = True
        with self.assertRaises(ValueError):
            validate_connection_report(report)


if __name__ == "__main__":
    unittest.main()
