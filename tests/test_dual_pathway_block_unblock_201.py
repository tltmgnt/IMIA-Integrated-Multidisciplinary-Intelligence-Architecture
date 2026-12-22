import hashlib
from dataclasses import replace
import pytest

from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS
from imia.dual_pathway_block_unblock_201 import (
    GATE_POLICY, RemediationEvidence, assess_unblock, evaluate_block_gate,
    evaluate_six_problem_block_control, validate_six_problem_block_control,
)

def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()

def gates(value=True):
    return {gate: value for gate, _, _ in GATE_POLICY}

def make_evidence(problem, gate, eid, org, signature=None, nonce=None, criteria=None):
    policy = next(row for row in GATE_POLICY if row[0] == gate)
    issuer = "issuer-" + eid
    return RemediationEvidence(eid, problem, gate, criteria or policy[1], sha(eid),
        issuer, org, nonce or "nonce-" + eid, "2026-12-22T12:00:00Z",
        signature if signature is not None else "trusted:" + issuer)

def trusted(issuer, payload, signature):
    return signature == "trusted:" + issuer and bool(payload)

def test_missing_gates_block():
    result = evaluate_block_gate(OPEN_PROBLEM_IDS[0], {})
    assert result.decision == "BLOCKED" and len(result.blockers) == 8

def test_false_gate_blocks():
    data = gates(); data["B4_KERNEL"] = False
    assert [x.gate_id for x in evaluate_block_gate(OPEN_PROBLEM_IDS[0], data).blockers] == ["B4_KERNEL"]

def test_none_gate_blocks():
    data = gates(); data["B2_FORMALIZATION"] = None
    assert evaluate_block_gate(OPEN_PROBLEM_IDS[0], data).decision == "BLOCKED"

def test_all_true_only_eligible_for_external_review():
    result = evaluate_block_gate(OPEN_PROBLEM_IDS[0], gates())
    assert result.decision == "ELIGIBLE_FOR_FINAL_EXTERNAL_REVIEW"
    assert result.proof_validity == "NOT_VERIFIED"

def test_unknown_problem_rejected():
    with pytest.raises(ValueError): evaluate_block_gate("poincare", {})

def test_unknown_gate_rejected():
    with pytest.raises(ValueError): evaluate_block_gate(OPEN_PROBLEM_IDS[0], {"B9": True})

def test_non_boolean_gate_rejected():
    with pytest.raises(ValueError): evaluate_block_gate(OPEN_PROBLEM_IDS[0], {"B1_STATEMENT": "yes"})

def test_two_org_signed_evidence_resolves_matching_gate_only():
    pid = OPEN_PROBLEM_IDS[0]
    result = evaluate_block_gate(pid, gates(False))
    rows = [make_evidence(pid, "B1_STATEMENT", "e1", "org-a"),
            make_evidence(pid, "B1_STATEMENT", "e2", "org-b")]
    unblocked = assess_unblock(result, rows, trusted_signature_verifier=trusted)
    assert "B1_STATEMENT" in unblocked.resolved_gate_ids
    assert len(unblocked.remaining_blockers) == 7

def test_same_org_does_not_unblock():
    pid = OPEN_PROBLEM_IDS[0]
    rows = [make_evidence(pid, "B1_STATEMENT", "e1", "org-a"),
            make_evidence(pid, "B1_STATEMENT", "e2", "org-a")]
    result = assess_unblock(evaluate_block_gate(pid, gates(False)), rows,
                            trusted_signature_verifier=trusted)
    assert "B1_STATEMENT" in [x.gate_id for x in result.remaining_blockers]

def test_missing_verifier_keeps_gate_blocked():
    pid = OPEN_PROBLEM_IDS[0]
    rows = [make_evidence(pid, "B1_STATEMENT", "e1", "org-a"),
            make_evidence(pid, "B1_STATEMENT", "e2", "org-b")]
    result = assess_unblock(evaluate_block_gate(pid, gates(False)), rows)
    assert result.remediations[0].status == "REMEDIATION_PENDING"

def test_bad_signatures_keep_gate_blocked():
    pid = OPEN_PROBLEM_IDS[0]
    rows = [make_evidence(pid, "B1_STATEMENT", "e1", "org-a", "bad"),
            make_evidence(pid, "B1_STATEMENT", "e2", "org-b", "bad")]
    result = assess_unblock(evaluate_block_gate(pid, gates(False)), rows,
                            trusted_signature_verifier=trusted)
    assert result.remediations[0].status == "REMEDIATION_PENDING"

def test_wrong_acceptance_criteria_rejected():
    pid = OPEN_PROBLEM_IDS[0]
    row = make_evidence(pid, "B1_STATEMENT", "e1", "org-a", criteria="WRONG")
    with pytest.raises(ValueError):
        assess_unblock(evaluate_block_gate(pid, {}), [row], trusted_signature_verifier=trusted)

def test_cross_problem_evidence_rejected():
    pid = OPEN_PROBLEM_IDS[0]
    row = make_evidence(OPEN_PROBLEM_IDS[1], "B1_STATEMENT", "e1", "org-a")
    with pytest.raises(ValueError):
        assess_unblock(evaluate_block_gate(pid, {}), [row], trusted_signature_verifier=trusted)

def test_duplicate_evidence_id_rejected():
    pid = OPEN_PROBLEM_IDS[0]
    rows = [make_evidence(pid, "B1_STATEMENT", "same", "org-a"),
            make_evidence(pid, "B1_STATEMENT", "same", "org-b", nonce="other")]
    with pytest.raises(ValueError):
        assess_unblock(evaluate_block_gate(pid, {}), rows, trusted_signature_verifier=trusted)

def test_duplicate_nonce_rejected():
    pid = OPEN_PROBLEM_IDS[0]
    rows = [make_evidence(pid, "B1_STATEMENT", "e1", "org-a", nonce="repeat"),
            make_evidence(pid, "B1_STATEMENT", "e2", "org-b", nonce="repeat")]
    with pytest.raises(ValueError):
        assess_unblock(evaluate_block_gate(pid, {}), rows, trusted_signature_verifier=trusted)

def test_bad_artifact_digest_rejected():
    pid = OPEN_PROBLEM_IDS[0]
    row = make_evidence(pid, "B1_STATEMENT", "e1", "org-a")
    with pytest.raises(ValueError):
        assess_unblock(evaluate_block_gate(pid, {}), [replace(row, artifact_sha256="bad")],
                       trusted_signature_verifier=trusted)

def test_evidence_for_already_satisfied_gate_does_not_mutate_state():
    pid = OPEN_PROBLEM_IDS[0]
    row = make_evidence(pid, "B1_STATEMENT", "e1", "org-a")
    result = assess_unblock(evaluate_block_gate(pid, gates()), [row],
                            trusted_signature_verifier=trusted)
    assert result.resolved_gate_ids == ()

def test_unblock_never_promotes_proof_state():
    result = assess_unblock(evaluate_block_gate(OPEN_PROBLEM_IDS[0], {}), [],
                            trusted_signature_verifier=trusted)
    assert (result.proof_validity, result.theorem_resolution, result.claim_state_mutated) == (
        "NOT_VERIFIED", "NOT_ASSESSED", False)

def test_missing_six_problem_inputs_all_blocked():
    report = evaluate_six_problem_block_control({})
    assert report.blocked_problem_count == 6
    assert report.eligible_for_external_review_count == 0

def test_one_ready_problem_leaves_five_blocked():
    report = evaluate_six_problem_block_control({OPEN_PROBLEM_IDS[0]: gates()})
    assert report.blocked_problem_count == 5

def test_all_six_ready_still_not_certified():
    data = {pid: gates() for pid in OPEN_PROBLEM_IDS}
    report = evaluate_six_problem_block_control(data)
    assert report.decision == "SIX_PROBLEM_PORTFOLIO_ELIGIBLE_FOR_EXTERNAL_REVIEW"
    assert report.proof_validity == "NOT_VERIFIED"

def test_unknown_problem_in_portfolio_rejected():
    with pytest.raises(ValueError): evaluate_six_problem_block_control({"poincare": gates()})

def test_report_digest_and_invariants():
    assert validate_six_problem_block_control(evaluate_six_problem_block_control({}))

def test_tampered_report_rejected():
    report = evaluate_six_problem_block_control({})
    with pytest.raises(ValueError):
        validate_six_problem_block_control(replace(report, blocked_problem_count=0))

def test_required_independence_cannot_be_less_than_two():
    with pytest.raises(ValueError):
        assess_unblock(evaluate_block_gate(OPEN_PROBLEM_IDS[0], {}), [],
                       required_independent_organizations=1)
