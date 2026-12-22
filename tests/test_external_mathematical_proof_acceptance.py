"""Synthetic tests for conservative external proof package evaluation."""
import dataclasses
import hashlib
import unittest

from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.external_mathematical_proof_acceptance import (
    ExternalProofPackage, ReviewerAttestation, ReplayReceipt,
    evaluate_external_proof_acceptance, validate_external_proof_acceptance_report,
)

def h(value):
    return hashlib.sha256(value.encode()).hexdigest()

def make_package(problem_id, portfolio=h("portfolio")):
    common = dict(
        statement_sha256=h(problem_id+"statement"),
        lean_source_sha256=h(problem_id+"source"),
        proof_artifact_sha256=h(problem_id+"proof"),
        theorem_declaration_sha256=h(problem_id+"decl"),
        toolchain_sha256=h("toolchain"), environment_sha256=h("env"),
        build_sha256=h("build"), project_sha256=h("project"),
        axiom_audit_sha256=h(problem_id+"axiom"),
        dependency_audit_sha256=h(problem_id+"deps"),
        independent_validation_sha256=h(problem_id+"independent"),
        final_portfolio_sha256=portfolio,
    )
    reviewers = tuple(ReviewerAttestation(
        f"reviewer-{i}", f"org-{i}", "full-proof-review", "ACCEPT",
        h(problem_id+f"review-{i}"), h(problem_id+f"attest-{i}"))
        for i in (1, 2))
    replays = tuple(ReplayReceipt(
        f"replay-{i}", f"runner-{i}", f"environment-{i}", "KERNEL_ACCEPTED",
        common["lean_source_sha256"], common["proof_artifact_sha256"],
        common["toolchain_sha256"], common["environment_sha256"],
        common["build_sha256"], common["project_sha256"], h(problem_id+f"receipt-{i}"))
        for i in (1, 2))
    return ExternalProofPackage(
        problem_id, "package-"+problem_id, "statement-"+problem_id, 1,
        "candidate-"+problem_id, **common, declaration_name="Main.theorem",
        axiom_audit_status="CONFORMANT", dependency_audit_status="CLOSED",
        unresolved_obligations=(), forbidden_constructs=(),
        reviewers=reviewers, replays=replays)

class ExternalProofAcceptanceTests(unittest.TestCase):
    def packages(self):
        return tuple(make_package(x) for x in OPEN_PROBLEM_IDS)

    def test_complete_six_problem_portfolio(self):
        report = evaluate_external_proof_acceptance("portfolio", h("portfolio"), self.packages())
        self.assertEqual(report.complete_package_count, 6)

    def test_positive_decision_is_not_certification(self):
        report = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        self.assertEqual(report.decision, "SIX_PACKAGES_COMPLETE_UNAUTHENTICATED_REVIEW_ONLY")

    def test_proof_validity_remains_unverified(self):
        report = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        self.assertEqual(report.proof_validity, "NOT_VERIFIED")

    def test_theorem_resolution_remains_unassessed(self):
        report = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        self.assertEqual(report.theorem_resolution, "NOT_ASSESSED")

    def test_claim_state_is_not_mutated(self):
        report = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        self.assertFalse(report.claim_state_mutated)

    def test_missing_problem_blocks(self):
        with self.assertRaises(ValueError):
            evaluate_external_proof_acceptance("p", h("portfolio"), self.packages()[:-1])

    def test_duplicate_problem_blocks(self):
        rows = self.packages()
        with self.assertRaises(ValueError):
            evaluate_external_proof_acceptance("p", h("portfolio"), rows[:-1] + (rows[0],))

    def test_solved_control_is_not_an_open_problem(self):
        with self.assertRaises(ValueError):
            make_package("poincare-conjecture").validate()

    def test_wrong_portfolio_digest_blocks(self):
        rows = self.packages()
        rows = rows[:-1] + (dataclasses.replace(rows[-1], final_portfolio_sha256=h("other")),)
        with self.assertRaises(ValueError):
            evaluate_external_proof_acceptance("p", h("portfolio"), rows)

    def test_missing_reviewer_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, reviewers=row.reviewers[:1]).validate()

    def test_same_organization_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        reviewers = (row.reviewers[0], dataclasses.replace(row.reviewers[1], organization=row.reviewers[0].organization))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, reviewers=reviewers).validate()

    def test_rejected_reviewer_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        reviewer = dataclasses.replace(row.reviewers[0], decision="REJECT", findings=("counterexample",))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, reviewers=(reviewer, row.reviewers[1])).validate()

    def test_inconclusive_reviewer_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        reviewer = dataclasses.replace(row.reviewers[0], decision="INCONCLUSIVE", findings=("unresolved",))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, reviewers=(reviewer, row.reviewers[1])).validate()

    def test_duplicate_reviewer_evidence_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        reviewers = (row.reviewers[0], dataclasses.replace(row.reviewers[1], evidence_sha256=row.reviewers[0].evidence_sha256))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, reviewers=reviewers).validate()

    def test_missing_replay_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, replays=row.replays[:1]).validate()

    def test_same_runner_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        replays = (row.replays[0], dataclasses.replace(row.replays[1], runner_id=row.replays[0].runner_id))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, replays=replays).validate()

    def test_same_environment_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        replays = (row.replays[0], dataclasses.replace(row.replays[1], environment_id=row.replays[0].environment_id))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, replays=replays).validate()

    def test_rejected_replay_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        replays = (dataclasses.replace(row.replays[0], status="REJECTED"), row.replays[1])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, replays=replays).validate()

    def test_artifact_binding_mismatch_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        replay = dataclasses.replace(row.replays[0], proof_artifact_sha256=h("different"))
        with self.assertRaises(ValueError):
            dataclasses.replace(row, replays=(replay, row.replays[1])).validate()

    def test_axiom_audit_must_be_conformant(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, axiom_audit_status="UNKNOWN").validate()

    def test_dependency_audit_must_be_closed(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, dependency_audit_status="OPEN").validate()

    def test_unresolved_obligations_block(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, unresolved_obligations=("goal-1",)).validate()

    def test_forbidden_constructs_block(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, forbidden_constructs=("sorry",)).validate()

    def test_invalid_digest_blocks(self):
        row = make_package(OPEN_PROBLEM_IDS[0])
        with self.assertRaises(ValueError):
            dataclasses.replace(row, statement_sha256="not-a-digest").validate()

    def test_report_tampering_is_detected(self):
        report = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        with self.assertRaises(ValueError):
            validate_external_proof_acceptance_report(dataclasses.replace(report, complete_package_count=5))

    def test_package_report_is_deterministic(self):
        a = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        b = evaluate_external_proof_acceptance("p", h("portfolio"), self.packages())
        self.assertEqual(a.report_sha256, b.report_sha256)
