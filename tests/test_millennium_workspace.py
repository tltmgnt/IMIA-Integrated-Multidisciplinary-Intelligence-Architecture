from imia.millennium import list_problems
from imia.millennium_workspace import (
    add_hypothesis, add_obligation, add_research_question,
    attach_evidence, attach_formal_check, attach_hypothesis_evidence, dashboard,
    initialize_workspace, load_workspace, new_workspace, record_evidence,
    record_experiment, save_workspace, update_obligation, validate_workspace,
)


def test_six_problem_workspaces_have_non_exhaustive_scaffolds():
    for problem in list_problems():
        workspace = new_workspace(problem.id)
        assert not validate_workspace(workspace)
        assert workspace["obligations"]
        assert workspace["obligation_decomposition"] == "INCOMPLETE_STARTER_SCAFFOLD"
        assert workspace["solution_claim"] is False
        assert dashboard(workspace)["obligations_total"] == len(problem.core_obligations)


def test_obligation_lifecycle_and_audit_links():
    workspace = new_workspace("p-vs-np")
    oid = add_obligation(workspace, "Prove a uniform lower bound for the target model")
    update_obligation(workspace, oid, "IN_PROGRESS", notes="Candidate route requires review")
    evidence_id = record_evidence(
        workspace, evidence_type="PAPER_REFERENCE", source="fixture:paper-001",
        payload_digest="a" * 64, provenance={"fixture": True},
        limitations=("Reference only; source authenticity not established.",),
    )
    attach_evidence(workspace, oid, evidence_id)
    attach_formal_check(workspace, oid, "lean-check-001", "PASSED")
    report = dashboard(workspace)
    assert report["obligations_by_status"]["IN_PROGRESS"] == 1
    assert report["evidence_links"] == 1
    assert report["formal_checks_by_status"]["PASSED"] == 1
    assert report["solution_claim"] is False
    assert workspace["claim_state"] == "PROPOSED"


def test_workspace_round_trip(tmp_path):
    path = tmp_path / "rh.json"
    workspace = new_workspace("riemann-hypothesis")
    save_workspace(workspace, path)
    loaded = load_workspace(path)
    assert dashboard(loaded) == dashboard(workspace)


def test_initialize_refuses_overwrite(tmp_path):
    path = initialize_workspace("hodge-conjecture", tmp_path)
    assert path.exists()
    try:
        initialize_workspace("hodge-conjecture", tmp_path)
    except FileExistsError:
        pass
    else:
        raise AssertionError("initialization must not overwrite an existing workspace")


def test_invalid_status_and_unknown_obligation_are_rejected():
    workspace = new_workspace("navier-stokes")
    try:
        update_obligation(workspace, "missing", "OPEN")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown obligation must be rejected")
    try:
        update_obligation(workspace, workspace["obligations"][0]["id"], "PROVEN")
    except ValueError:
        pass
    else:
        raise AssertionError("uncontrolled PROVEN state must be rejected")



def test_workspace_obligations_register_as_proposed_proof_claims():
    from imia.proof_registry import ProofRegistry
    from imia.millennium_workspace import register_obligation_claims, load_workspace_proof_registry

    workspace = new_workspace("p-vs-np")
    registry, mapping = register_obligation_claims(workspace, ProofRegistry())
    assert len(mapping) == len(workspace["obligations"])
    assert all(claim.status == "PROPOSED" for claim in registry.claims)
    assert all(item["claim_id"] for item in workspace["obligations"])
    assert load_workspace_proof_registry(workspace).validate() == []
    assert workspace["solution_claim"] is False


def test_registry_link_rejects_conflicting_claim_statement():
    from imia.proof_registry import Claim, ProofRegistry
    from imia.millennium_workspace import register_obligation_claims

    workspace = new_workspace("riemann-hypothesis")
    obligation = workspace["obligations"][0]
    claim_id = f"millennium:riemann-hypothesis:{obligation['id']}"
    registry = ProofRegistry(claims=[Claim(id=claim_id, statement="Different theorem")])
    try:
        register_obligation_claims(workspace, registry)
    except ValueError as error:
        assert "conflicts" in str(error)
    else:
        raise AssertionError("conflicting theorem statements must not be silently linked")


def test_formal_checks_sync_from_registry_without_claim_promotion():
    from imia.proof_registry import Claim, FormalCheckEvidence, ProofRegistry
    from imia.millennium_workspace import register_obligation_claims, synchronize_formal_checks

    workspace = new_workspace("hodge-conjecture")
    obligation = workspace["obligations"][0]
    registry = ProofRegistry(claims=[Claim(
        id=f"millennium:hodge-conjecture:{obligation['id']}",
        statement=obligation["statement"],
        status="PROPOSED",
    )])
    registry, _ = register_obligation_claims(workspace, registry)
    claim_id = obligation["claim_id"]
    registry.formal_checks.append(FormalCheckEvidence(
        id="lean-check-hodge-001",
        claim_id=claim_id,
        theorem_name="HodgeStarter",
        formal_check_status="FORMAL_CHECK_PASSED",
        artifact_sha256="a" * 64,
        record={"theorem_statement": obligation["statement"]},
    ))
    assert synchronize_formal_checks(workspace, registry) == 1
    assert obligation["formal_check_ids"] == ["lean-check-hodge-001"]
    assert workspace["formal_checks"][0]["status"] == "PASSED"
    assert registry.claims[0].status == "PROPOSED"
    assert workspace["claim_state"] == "PROPOSED"


def test_workspace_prerequisite_audit_uses_linked_claim():
    from imia.proof_registry import Claim, FormalCheckEvidence, ProofRegistry
    from imia.theorem_traceability import register_theorem_claim_mapping
    from imia.millennium_workspace import register_obligation_claims, audit_workspace_obligation

    workspace = new_workspace("birch-swinnerton-dyer")
    obligation = workspace["obligations"][0]
    registry = ProofRegistry(claims=[Claim(
        id=f"millennium:birch-swinnerton-dyer:{obligation['id']}",
        statement=obligation["statement"],
    )])
    registry, _ = register_obligation_claims(workspace, registry)
    claim_id = obligation["claim_id"]
    registry.formal_checks.append(FormalCheckEvidence(
        id="bsd-formal-001",
        claim_id=claim_id,
        theorem_name="BSDStarter",
        formal_check_status="FORMAL_CHECK_PASSED",
        artifact_sha256="b" * 64,
        record={"theorem_statement": obligation["statement"]},
    ))
    registry = register_theorem_claim_mapping(
        registry,
        review_id="bsd-review-001",
        claim_id=claim_id,
        formal_check_id="bsd-formal-001",
        decision="APPROVED",
        reviewer="independent-reviewer",
        review_record_id="review-record-001",
        mapping_rationale="Exact statement correspondence reviewed.",
    )
    report = audit_workspace_obligation(
        workspace, obligation["id"], registry, formal_check_id="bsd-formal-001"
    )
    assert report["prerequisites_clear"] is True
    assert report["mutated"] is False
    assert registry.claims[0].status == "PROPOSED"



def test_workspace_records_scope_questions_hypotheses_experiments_and_evidence():
    workspace = new_workspace("riemann-hypothesis")
    obligation_id = add_obligation(
        workspace, "Reproduce a finite computational observation within its declared scope",
        kind="bounded_computational_probe", required=True,
    )
    question_id = add_research_question(
        workspace,
        "Does the finite reciprocal-square probe satisfy its encoded bound?",
        scope="Finite sum over n=1..100 only; not a statement about zeta zeros.",
        related_obligation_ids=(obligation_id,),
    )
    hypothesis_id = add_hypothesis(
        workspace, question_id,
        "The encoded finite sum lies strictly between one and two.",
        falsifiable_prediction="The exact rational result satisfies 1 < sum < 2.",
        assumptions=("Exact rational arithmetic is used.",),
    )
    input_digest = "b" * 64
    output_digest = "c" * 64
    experiment_id = record_experiment(
        workspace, hypothesis_id,
        adapter_id="imia.millennium-probe.riemann",
        adapter_version="1.0.0",
        input_digest=input_digest,
        output_digest=output_digest,
        replay_digest=output_digest,
        execution_identity={"runtime": "same_process", "python": "3.11"},
        outcome="CHECK_PASSED",
        scope="Finite reciprocal-square sum, not zeta zeros.",
        limitations=("Same-runtime replay is not independent reproduction.",
                     "No statement about nontrivial zeta zeros is established."),
    )
    evidence_id = record_evidence(
        workspace,
        evidence_type="BOUNDED_COMPUTATIONAL_OBSERVATION",
        source="imia.six_campaign_cycle",
        payload_digest=output_digest,
        provenance={"adapter_id": "imia.millennium-probe.riemann",
                    "adapter_version": "1.0.0",
                    "experiment_id": experiment_id},
        limitations=("Source authentication is not established.",
                     "Independent reproduction and formal proof were not run."),
    )
    attach_evidence(workspace, obligation_id, evidence_id)
    attach_hypothesis_evidence(workspace, hypothesis_id, evidence_id)
    update_obligation(workspace, obligation_id, "IN_PROGRESS")
    report = dashboard(workspace)
    assert not validate_workspace(workspace)
    assert report["research_questions_total"] == 1
    assert report["hypotheses_total"] == 1
    assert report["experiments_total"] == 1
    assert report["evidence_records_total"] == 1
    assert report["independently_verified_evidence_total"] == 0
    assert report["experiments_replayed_total"] == 1
    assert report["independent_reproductions_total"] == 0
    assert report["solution_claim"] is False
    assert workspace["claim_state"] == "PROPOSED"


def test_workspace_v1_migrates_additively_without_inventing_records(tmp_path):
    workspace = new_workspace("hodge-conjecture")
    workspace["schema"] = "imia.millennium.workspace.v1"
    workspace.pop("research_questions")
    workspace.pop("experiments")
    path = tmp_path / "legacy-v1.json"
    save_workspace(workspace, path)
    loaded = load_workspace(path)
    assert loaded["schema"] == "imia.millennium.workspace.v2"
    assert loaded["research_questions"] == []
    assert loaded["hypotheses"] == []
    assert loaded["experiments"] == []
    assert loaded["evidence"] == []
    assert not validate_workspace(loaded)


def test_workspace_rejects_orphaned_evidence_and_bad_digest():
    workspace = new_workspace("p-vs-np")
    obligation_id = workspace["obligations"][0]["id"]
    try:
        attach_evidence(workspace, obligation_id, "missing-evidence")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown evidence must not be attached")
    try:
        record_evidence(
            workspace, evidence_type="BOUNDED_PROBE", source="test",
            payload_digest="not-a-sha256", provenance={},
            limitations=("No scientific claim.",),
        )
    except ValueError:
        pass
    else:
        raise AssertionError("invalid evidence digest must be rejected")
