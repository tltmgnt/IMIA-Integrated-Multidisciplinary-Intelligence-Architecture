import pytest

from imia.research_event_store import ResearchEventStore
from imia.cnf_event_handlers import (
    CNF_EVENT_CONTRACTS,
    CNFEventHandlerError,
    SOURCE_COMPONENT,
    dispatch_cnf_event,
)

COMMIT = "a" * 40
INVENTORY = "b" * 64
ARTIFACT = "artifact:sha256:" + "c" * 64


class ClassifierOccurrence:
    def __init__(self, event_id, evidence):
        self.event_id = event_id
        self.evidence = evidence
        self.occurrence_id = f"occ-{event_id}"


def evidence_for(event_id):
    keys = {
        "E001": ["input_sha256", "variables", "clauses"],
        "E002": ["empty_formula"],
        "E003": ["contains_empty_clause"],
        "E004": ["variable_count"],
        "E005": ["clause_count"],
        "E006": ["clauses_with_duplicate_literals"],
        "E007": ["duplicate_clauses"],
        "E008": ["tautological_clauses"],
        "E009": ["line", "diagnostic", "input_sha256"],
        "E010": ["line", "diagnostic", "input_sha256"],
        "E011": ["line", "diagnostic", "input_sha256"],
        "E012": ["line", "diagnostic", "input_sha256"],
        "E013": ["expected_variable_count", "actual_variable_count"],
        "E014": ["expected_histogram", "actual_histogram"],
        "E015": ["expected_literal_count", "actual_literal_count"],
        "E016": ["expected_sha256", "actual_sha256"],
        "E017": ["captured_sha256", "current_sha256"],
        "E018": ["input_sha256", "equivalent_encoding_sha256"],
        "E019": ["input_sha256", "canonical_sha256"],
        "E020": ["profile_message", "input_sha256"],
    }
    return [("DIMACS profile requires ASCII input bytes" if key == "profile_message" else f"{key}=fixture") for key in keys[event_id]]


def catalog_definition(event_id):
    contract = CNF_EVENT_CONTRACTS[event_id]
    return {
        "event_id": contract.event_id,
        "eventuality": contract.eventuality,
        "required_response": contract.required_response,
        "proposed_transition": contract.proposed_transition,
        "terminal_disposition": contract.terminal_disposition,
        "source_component": SOURCE_COMPONENT,
    }


def dispatch(store, event_id, **overrides):
    args = {
        "catalog_event": catalog_definition(event_id),
        "source_commit": COMMIT,
        "executor_id": "cnf-worker",
        "environment_id": "isolated-cnf-sandbox",
        "attempt": 1,
        "artifact_refs": [ARTIFACT],
        "inventory_digest": INVENTORY,
    }
    args.update(overrides)
    return dispatch_cnf_event(
        store, "cnf-campaign", ClassifierOccurrence(event_id, evidence_for(event_id)), **args
    )


def test_all_twenty_cnf_events_have_distinct_explicit_handlers_and_durable_receipts(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    assert set(CNF_EVENT_CONTRACTS) == {f"E{i:03}" for i in range(1, 21)}
    results = [dispatch(store, event_id) for event_id in CNF_EVENT_CONTRACTS]
    assert len({result["handler_ref"] for result in results}) == 20
    assert all(result["coverage_status"] == "NOT_VERIFIED" for result in results)
    assert all(result["promotion"] == "NOT_AUTHORIZED" for result in results)
    assert all(item["payload"]["promotion"] == "NOT_AUTHORIZED" for item in store.read_events("cnf-campaign"))
    assert store.verify("cnf-campaign")["valid"] is True


@pytest.mark.parametrize("event_id", list(CNF_EVENT_CONTRACTS))
def test_each_handler_rejects_missing_event_specific_classifier_evidence(tmp_path, event_id):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(CNFEventHandlerError, match="missing required keys"):
        dispatch_cnf_event(
            store, "cnf-campaign", ClassifierOccurrence(event_id, []),
            catalog_event=catalog_definition(event_id), source_commit=COMMIT,
            executor_id="worker", environment_id="sandbox", attempt=1,
            artifact_refs=[ARTIFACT], inventory_digest=INVENTORY,
        )
    assert store.read_events("cnf-campaign") == []


def test_wrong_canonical_definition_is_rejected_before_persistence(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    definition = catalog_definition("E009")
    definition["source_component"] = "untrusted/other.py"
    with pytest.raises(CNFEventHandlerError, match="definition mismatch"):
        dispatch(store, "E009", catalog_event=definition)
    assert store.read_events("cnf-campaign") == []


def test_transition_drift_and_unknown_events_fail_closed(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    definition = catalog_definition("E016")
    definition["proposed_transition"] = "CONTINUE"
    with pytest.raises(CNFEventHandlerError, match="proposed_transition"):
        dispatch(store, "E016", catalog_event=definition)
    with pytest.raises(CNFEventHandlerError, match="no event-specific"):
        dispatch_cnf_event(
            store, "cnf-campaign", ClassifierOccurrence("E021", ["x=y"]),
            catalog_event={}, source_commit=COMMIT, executor_id="worker",
            environment_id="sandbox", attempt=1, artifact_refs=[ARTIFACT],
            inventory_digest=INVENTORY,
        )
    assert store.read_events("cnf-campaign") == []


@pytest.mark.parametrize("artifact_refs", [[], ["artifact:sha256:short"], ["mutable://latest"]])
def test_unverifiable_artifacts_are_rejected(tmp_path, artifact_refs):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(CNFEventHandlerError, match="content-addressed"):
        dispatch(store, "E001", artifact_refs=artifact_refs)
    assert store.read_events("cnf-campaign") == []


def test_wrong_source_commit_and_duplicate_occurrence_are_rejected_by_receipt_boundary(tmp_path):
    store = ResearchEventStore(tmp_path / "events.sqlite")
    with pytest.raises(ValueError, match="full 40-character"):
        dispatch(store, "E001", source_commit="main")
    dispatch(store, "E001")
    with pytest.raises(ValueError, match="duplicate occurrence"):
        dispatch(store, "E001")
    assert len(store.read_events("cnf-campaign")) == 1
