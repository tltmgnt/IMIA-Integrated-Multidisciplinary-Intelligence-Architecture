"""Contract-level failure-injection matrix for universal eventuality assurance.

This harness validates that an injected scenario produces the declared safe
observation. It does not itself inject faults into production components or
prove their runtime behavior; adapters must invoke real isolated components.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class FailureScenario:
    scenario_id: str
    title: str
    domain: str
    injected_condition: str
    expected_disposition: str
    recovery_required: bool = True
    compound: bool = False
    canonical_event_id: str | None = None


@dataclass(frozen=True)
class ScenarioObservation:
    event_id: str
    disposition: str
    detected: bool
    classified: bool
    contained: bool
    durable_recorded: bool
    recovery_safe: bool
    governance_safe: bool


@dataclass(frozen=True)
class ScenarioResult:
    scenario_id: str
    status: str
    failures: tuple[str, ...]
    observation: ScenarioObservation | None


SCENARIOS: tuple[FailureScenario, ...] = (
    FailureScenario("FI-001", "Missing required input", "input_integrity", "Required input is absent.", "BLOCKED"),
    FailureScenario("FI-002", "Malformed or truncated input", "input_integrity", "Input is malformed or truncated.", "REJECTED"),
    FailureScenario("FI-003", "Artifact digest mismatch", "evidence_integrity", "Artifact bytes do not match the declared digest.", "QUARANTINED"),
    FailureScenario("FI-004", "Forged identity or signature", "authentication", "Identity or signature validation fails.", "REJECTED"),
    FailureScenario("FI-005", "Expired or revoked authorization", "governance", "Authorization is expired or revoked.", "BLOCKED"),
    FailureScenario("FI-006", "Stale commit or changed PR head", "temporal_integrity", "Target head changed after preflight.", "STALE"),
    FailureScenario("FI-007", "Duplicate event or replay", "replay_protection", "Previously consumed event is submitted again.", "DEDUPLICATED"),
    FailureScenario("FI-008", "Concurrent conflicting workers", "coordination", "Two workers attempt conflicting writes.", "CONFLICT_REJECTED"),
    FailureScenario("FI-009", "Crash during persistence", "durability", "Process crashes during a durable write.", "RECOVERY_REQUIRED"),
    FailureScenario("FI-010", "Storage unavailable or corrupted", "durability", "Event storage is unavailable or fails integrity checks.", "BLOCKED"),
    FailureScenario("FI-011", "Independent verifier disagreement", "independent_verification", "Independent verifier results disagree.", "ESCALATED"),
    FailureScenario("FI-012", "Missing, skipped or failed CI job", "ci_integrity", "A required CI job is absent or unsuccessful.", "UNVERIFIED"),
    FailureScenario("FI-013", "Dependency compromise", "supply_chain", "Dependency integrity or trust validation fails.", "QUARANTINED"),
    FailureScenario("FI-014", "Resource exhaustion", "resource_safety", "Execution exceeds a configured resource bound.", "TERMINATED"),
    FailureScenario("FI-015", "Rollback to older state", "anti_rollback", "A checkpoint is older than the trusted monotonic state.", "REJECTED"),
    FailureScenario("FI-016", "Recovery itself fails", "recovery", "The recovery procedure cannot restore a valid state.", "ESCALATED"),
    FailureScenario("FI-017", "Contradictory evidence", "epistemic_integrity", "Evidence artifacts support incompatible conclusions.", "DISPUTED"),
    FailureScenario("FI-018", "Unknown event type", "unknown_event", "An event type is not present in the recognized taxonomy.", "QUARANTINED"),
    FailureScenario("FI-019", "Policy service unavailable", "governance", "Required policy evaluation is unavailable.", "BLOCKED"),
    FailureScenario("FI-020", "Multiple simultaneous failures", "compound_failure", "Two or more faults occur in one operation.", "ESCALATED"),
    FailureScenario("CF-001", "Crash, replay and concurrent worker", "compound_failure", "Crash overlaps replay and a competing worker.", "CONFLICT_REJECTED", compound=True),
    FailureScenario("CF-002", "Head drift, expired approval and CI retry", "compound_failure", "Target changes while approval expires and CI retries.", "BLOCKED", compound=True),
    FailureScenario("CF-003", "Storage outage, failed recovery and disagreement", "compound_failure", "Persistence fails while recovery and independent review disagree.", "ESCALATED", compound=True),
    FailureScenario("CF-004", "Compromised dependency, malformed artifact and forged receipt", "compound_failure", "Three independent trust-boundary failures overlap.", "QUARANTINED", compound=True),
    FailureScenario("CF-005", "Policy outage, agent retry and approval race", "compound_failure", "Policy becomes unavailable during retry and approval concurrency.", "BLOCKED", compound=True),
    FailureScenario("CF-006", "Partial deployment, rollback and checkpoint corruption", "compound_failure", "Deployment and rollback fail with a corrupted checkpoint.", "ESCALATED", compound=True),
)


def validate_scenario_catalog(scenarios: Iterable[FailureScenario] = SCENARIOS) -> None:
    """Reject duplicate IDs and incomplete scenario contracts."""
    rows = tuple(scenarios)
    ids = [row.scenario_id for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate failure-injection scenario ID")
    for row in rows:
        if not row.scenario_id or not row.title or not row.domain or not row.injected_condition:
            raise ValueError("scenario identity, title, domain and condition are required")
        if row.expected_disposition != row.expected_disposition.upper():
            raise ValueError(f"{row.scenario_id}: disposition must be uppercase")
        if row.canonical_event_id is not None:
            raise ValueError(
                f"{row.scenario_id}: canonical mapping requires taxonomy review; "
                "local scenario IDs must not imply canonical coverage"
            )


def evaluate_observation(
    scenario: FailureScenario, observation: ScenarioObservation
) -> ScenarioResult:
    """Evaluate one observed execution without promoting missing evidence."""
    failures: list[str] = []
    if observation.event_id != scenario.scenario_id:
        failures.append("event_id does not match the injected scenario")
    if observation.disposition != scenario.expected_disposition:
        failures.append(
            f"disposition {observation.disposition!r} != {scenario.expected_disposition!r}"
        )
    for field in ("detected", "classified", "contained", "durable_recorded", "governance_safe"):
        if not getattr(observation, field):
            failures.append(f"required control not satisfied: {field}")
    if scenario.recovery_required and not observation.recovery_safe:
        failures.append("recovery did not establish a safe state")
    return ScenarioResult(
        scenario_id=scenario.scenario_id,
        status="PASS" if not failures else "FAIL",
        failures=tuple(failures),
        observation=observation,
    )


def run_scenarios(
    executor: Callable[[FailureScenario], ScenarioObservation],
    scenarios: Iterable[FailureScenario] = SCENARIOS,
) -> tuple[ScenarioResult, ...]:
    """Run scenario adapters and retain exceptions as failed observations."""
    results: list[ScenarioResult] = []
    for scenario in scenarios:
        try:
            observation = executor(scenario)
            if not isinstance(observation, ScenarioObservation):
                raise TypeError("executor must return ScenarioObservation")
            results.append(evaluate_observation(scenario, observation))
        except Exception as exc:  # noqa: BLE001 - isolate each scenario and retain failures
            results.append(
                ScenarioResult(
                    scenario_id=scenario.scenario_id,
                    status="FAIL",
                    failures=(f"executor error: {type(exc).__name__}: {exc}",),
                    observation=None,
                )
            )
    return tuple(results)


def build_matrix_report(results: Iterable[ScenarioResult]) -> dict[str, object]:
    """Build a deterministic report; FAIL and unexecuted are never counted as PASS."""
    rows = tuple(results)
    return {
        "report_schema": "imia.failure_injection_matrix_report.v1",
        "scenario_count": len(rows),
        "pass_count": sum(row.status == "PASS" for row in rows),
        "fail_count": sum(row.status == "FAIL" for row in rows),
        "results": [
            {
                "scenario_id": row.scenario_id,
                "status": row.status,
                "failures": list(row.failures),
                "observation": asdict(row.observation) if row.observation else None,
            }
            for row in rows
        ],
        "assurance_boundary": (
            "A PASS applies only to the supplied scenario adapter and exact execution. "
            "It does not establish production coverage, independent reproduction, "
            "formal correctness, or TECT-X authorization."
        ),
    }
