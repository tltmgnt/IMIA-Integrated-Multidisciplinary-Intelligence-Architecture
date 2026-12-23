from datetime import datetime, timezone
from dataclasses import replace
from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.evidence import EvidenceRecord
from imia.proof_registry import Claim, Dependency, ProofRegistry
from imia.tic_claim_links import TICClaimLinkRegistry
from imia.tic_finding import TICFinding, canonical_finding_digest
from imia.tic_research_issues import TICResearchIssue, TICResearchIssueRegistry
from imia.tic_reconciliation import SCHEMA, reconcile_tic_state

def fixture():
    payload = {"gaps": [{"id": "g1"}]}
    finding = TICFinding("f1", "2026-12-23T12:00:00Z", "observed", "target", "dataset",
        "a" * 64, ("obs",), {"metric": "euclidean", "construction": "vietoris-rips", "max_dimension": 2},
        {"name": "reference", "version": "1"},
        {"payload": payload, "output_sha256": canonical_finding_digest(payload)},
        {"status": "UNKNOWN", "details": None}, ("dataset", "obs", "source"))
    evidence = CampaignEvidenceRegistry()
    for key, kind, meta in (("dataset", "dataset", {"sha256": "a" * 64}),
                            ("obs", "measurement", {}), ("source", "source", {})):
        evidence.register_evidence(EvidenceRecord(key, "source:" + key, "fixture://" + key, kind,
            datetime.now(timezone.utc).isoformat(), "fixture", metadata=meta))
    proofs = ProofRegistry(claims=[Claim("c1", "Claim one", "SUPPORTED", ("dataset", "obs", "source")),
        Claim("c2", "Downstream claim", "SUPPORTED", ("dataset",))],
        dependencies=[Dependency("c1", "c2")])
    links = TICClaimLinkRegistry()
    links.propose(finding, proofs, link_id="l1", claim_id="c1", relation="SUPPORTS", rationale="fixture")
    issues = TICResearchIssueRegistry([TICResearchIssue("i1", "UNCERTAINTY", ("f1",), ("c1",),
        "Uncertainty remains unresolved", evidence_ids=("dataset",))])
    return {"f1": finding}, links, issues, evidence, proofs

def test_reconciliation_snapshot_is_valid_and_non_mutating():
    args = fixture()
    before = args[4].claims[:]
    result = reconcile_tic_state(*args)
    assert result["valid"] and result["schema"] == SCHEMA
    assert result["conflicting_claim_ids"] == []
    assert args[4].claims == before and result["claim_states_mutated"] is False

def test_changed_evidence_flags_linked_and_downstream_claims():
    args = fixture()
    baseline = reconcile_tic_state(*args)
    args[3].evidence["dataset"].metadata["revision"] = "changed"
    result = reconcile_tic_state(*args, previous_snapshot=baseline)
    assert "evidence:dataset" in result["changed_dependencies"]
    assert result["revalidation_required_claim_ids"] == ["c1", "c2"]

def test_conflicting_support_and_contradiction_links_are_preserved():
    findings, links, issues, evidence, proofs = fixture()
    links.propose(findings["f1"], proofs, link_id="l2", claim_id="c1",
                  relation="CONTRADICTS", rationale="competing interpretation")
    result = reconcile_tic_state(findings, links, issues, evidence, proofs)
    assert result["conflicting_claim_ids"] == ["c1"] and result["valid"]

def test_stale_finding_link_is_reported():
    findings, links, issues, evidence, proofs = fixture()
    findings["f1"] = replace(findings["f1"], provenance={"revision": "changed"})
    result = reconcile_tic_state(findings, links, issues, evidence, proofs)
    assert not result["valid"]
    assert any("finding digest changed" in x for x in result["errors"])

def test_unresolved_issue_reference_fails_closed():
    findings, links, issues, evidence, proofs = fixture()
    issues.issues.append(TICResearchIssue("i2", "CONTRADICTION", ("absent",), ("c1",), "broken ref"))
    result = reconcile_tic_state(findings, links, issues, evidence, proofs)
    assert not result["valid"]
    assert any("unresolved finding reference: absent" in x for x in result["errors"])

def test_invalid_prior_snapshot_is_reported():
    result = reconcile_tic_state(*fixture(), previous_snapshot={"schema": "wrong"})
    assert not result["valid"]
