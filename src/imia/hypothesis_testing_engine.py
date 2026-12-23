"""Structured mathematical hypothesis testing and proof-obligation planning.

Finite-domain results are bounded computational evidence. They never establish
universal truth, and this module does not mutate theorem or claim registries.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Any, Callable, Iterable

SCHEMA = "imia.mathematical-hypothesis-testing.v1"
OUTCOMES = frozenset({
    "REFUTED_WITHIN_DECLARED_DOMAIN",
    "NO_COUNTEREXAMPLE_FOUND_WITHIN_DECLARED_DOMAIN",
    "INCONCLUSIVE",
})


def _canonical_digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class MathematicalStatement:
    """A deliberately explicit statement schema; text alone is not formalization."""
    predicate: str
    variables: tuple[str, ...]
    quantifiers: tuple[str, ...]
    assumptions: tuple[str, ...]
    domain: dict[str, Any]
    conclusion: str

    def validate(self) -> tuple[str, ...]:
        errors: list[str] = []
        if not _nonempty(self.predicate):
            errors.append("predicate must be a nonempty expression")
        if not self.variables or any(not _nonempty(x) for x in self.variables):
            errors.append("at least one named variable is required")
        if len(self.variables) != len(set(self.variables)):
            errors.append("variable names must be unique")
        if len(self.quantifiers) != len(self.variables):
            errors.append("each variable must have an explicit quantifier")
        if any(x not in {"forall", "exists"} for x in self.quantifiers):
            errors.append("quantifiers must be forall or exists")
        if any(not _nonempty(x) for x in self.assumptions):
            errors.append("assumptions must be nonempty strings")
        if not isinstance(self.domain, dict) or not self.domain:
            errors.append("a nonempty declared domain is required")
        if not _nonempty(self.conclusion):
            errors.append("conclusion must be a nonempty statement")
        try:
            _canonical_digest(asdict(self))
        except (TypeError, ValueError):
            errors.append("statement must be canonical JSON data")
        return tuple(errors)


@dataclass(frozen=True)
class ProofObligation:
    obligation_id: str
    hypothesis_id: str
    kind: str
    description: str
    required_artifact: str
    status: str = "OPEN"


@dataclass(frozen=True)
class CounterexampleReport:
    hypothesis_id: str
    outcome: str
    tested_count: int
    counterexamples: tuple[dict[str, Any], ...]
    domain_digest: str
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class HypothesisAssessment:
    schema: str
    hypothesis_id: str
    source_status: str
    statement_digest: str
    proof_obligations: tuple[ProofObligation, ...]
    counterexample_report: CounterexampleReport | None
    formal_proof_status: str
    theorem_verified: bool
    limitations: tuple[str, ...]


class MathematicalHypothesisTestingEngine:
    """Convert proposed hypotheses into explicit statements and reviewable tests."""

    def prepare(
        self,
        hypothesis: dict[str, Any],
        statement: MathematicalStatement,
    ) -> HypothesisAssessment:
        if not isinstance(hypothesis, dict):
            raise TypeError("hypothesis must be a mapping")
        hypothesis_id = hypothesis.get("hypothesis_id")
        if not _nonempty(hypothesis_id):
            raise ValueError("hypothesis_id is required")
        if hypothesis.get("status") != "PROPOSED":
            raise ValueError("only PROPOSED hypotheses may enter this workflow")
        if not _nonempty(hypothesis.get("statement")):
            raise ValueError("source hypothesis statement is required")
        basis = hypothesis.get("basis")
        if not isinstance(basis, dict):
            raise ValueError("evidence-linked hypothesis basis is required")
        evidence_ids = basis.get("evidence_ids", [])
        if not isinstance(evidence_ids, list) or not evidence_ids or any(
            not _nonempty(item) for item in evidence_ids
        ):
            raise ValueError("hypothesis basis must contain evidence_ids")
        errors = statement.validate()
        if errors:
            raise ValueError("invalid mathematical statement: " + "; ".join(errors))

        statement_data = asdict(statement)
        statement_digest = _canonical_digest(statement_data)
        obligation_specs = (
            ("DEFINITIONAL_PRECISION", "Resolve every term, symbol, and quantifier.",
             "definition_and_notation_record"),
            ("ASSUMPTION_AUDIT", "Justify, scope, and test each assumption.",
             "assumption_register"),
            ("DOMAIN_JUSTIFICATION", "Justify the declared domain and its boundaries.",
             "domain_specification"),
            ("COUNTEREXAMPLE_SEARCH", "Search the declared domain and retain all failures.",
             "counterexample_search_record"),
            ("FORMAL_PROOF", "Construct a proof of the universal statement from its assumptions.",
             "proof_artifact"),
            ("INDEPENDENT_VERIFICATION", "Independently check the proof artifact and statement mapping.",
             "independent_verification_record"),
        )
        obligations = []
        for kind, description, artifact in obligation_specs:
            oid = "PO-" + _canonical_digest({
                "hypothesis_id": hypothesis_id, "statement": statement_digest,
                "kind": kind,
            })[:20]
            obligations.append(ProofObligation(oid, hypothesis_id, kind, description, artifact))
        return HypothesisAssessment(
            schema=SCHEMA,
            hypothesis_id=hypothesis_id,
            source_status="PROPOSED",
            statement_digest=statement_digest,
            proof_obligations=tuple(obligations),
            counterexample_report=None,
            formal_proof_status="NOT_SUBMITTED",
            theorem_verified=False,
            limitations=(
                "A structured statement is not automatically a correct formalization of its source hypothesis.",
                "Proof obligations are plans, not completed proofs.",
                "No claim registry or theorem status is changed by this engine.",
            ),
        )

    def search_finite_domain(
        self,
        assessment: HypothesisAssessment,
        assignments: Iterable[dict[str, Any]],
        predicate: Callable[[dict[str, Any]], bool],
    ) -> CounterexampleReport:
        """Evaluate explicit assignments; a false result refutes only that tested instance."""
        if not isinstance(assessment, HypothesisAssessment):
            raise TypeError("assessment must be a HypothesisAssessment")
        if not callable(predicate):
            raise TypeError("predicate must be callable")
        tested: list[dict[str, Any]] = []
        counterexamples: list[dict[str, Any]] = []
        try:
            iterator = iter(assignments)
            for assignment in iterator:
                if not isinstance(assignment, dict):
                    raise TypeError("each assignment must be a mapping")
                # Snapshot to ensure the digest and retained result describe the tested input.
                snapshot = json.loads(json.dumps(assignment, sort_keys=True, allow_nan=False))
                holds = predicate(dict(snapshot))
                if not isinstance(holds, bool):
                    raise TypeError("predicate must return bool")
                tested.append(snapshot)
                if not holds:
                    counterexamples.append(snapshot)
        except Exception as exc:
            return CounterexampleReport(
                assessment.hypothesis_id, "INCONCLUSIVE", len(tested),
                tuple(counterexamples), _canonical_digest(tested),
                ("Search interrupted or invalid: " + type(exc).__name__ + ": " + str(exc),
                 "No universal conclusion follows from this bounded search."),
            )
        outcome = (
            "REFUTED_WITHIN_DECLARED_DOMAIN" if counterexamples
            else "NO_COUNTEREXAMPLE_FOUND_WITHIN_DECLARED_DOMAIN"
        )
        return CounterexampleReport(
            assessment.hypothesis_id, outcome, len(tested),
            tuple(counterexamples), _canonical_digest(tested),
            ("Only the supplied finite assignments were tested.",
             "No counterexample found does not prove a universal statement.",
             "A counterexample refutes only the encoded statement instance if the encoding and assumptions are correct."),
        )

    def attach_counterexample_report(
        self, assessment: HypothesisAssessment, report: CounterexampleReport
    ) -> HypothesisAssessment:
        if assessment.hypothesis_id != report.hypothesis_id:
            raise ValueError("counterexample report belongs to a different hypothesis")
        if report.outcome not in OUTCOMES:
            raise ValueError("unsupported counterexample outcome")
        return HypothesisAssessment(
            schema=assessment.schema,
            hypothesis_id=assessment.hypothesis_id,
            source_status=assessment.source_status,
            statement_digest=assessment.statement_digest,
            proof_obligations=assessment.proof_obligations,
            counterexample_report=report,
            formal_proof_status=assessment.formal_proof_status,
            theorem_verified=False,
            limitations=assessment.limitations + (
                "Finite-domain testing does not establish theorem truth.",
            ),
        )

    def record_formal_artifact(
        self, assessment: HypothesisAssessment, artifact: dict[str, Any]
    ) -> HypothesisAssessment:
        """Retain a formal artifact as unverified until an external checker is evidenced."""
        if not isinstance(artifact, dict) or not _nonempty(artifact.get("artifact_id")):
            raise ValueError("formal artifact requires artifact_id")
        if not _nonempty(artifact.get("content")):
            raise ValueError("formal artifact requires source content")
        if artifact.get("checker_status") not in {"NOT_RUN", "PASSED", "FAILED"}:
            raise ValueError("checker_status must be NOT_RUN, PASSED, or FAILED")
        # Even a supplied PASSED label is not trusted without a verifier record binding
        # the exact statement, source, toolchain, and execution result.
        return HypothesisAssessment(
            schema=assessment.schema,
            hypothesis_id=assessment.hypothesis_id,
            source_status=assessment.source_status,
            statement_digest=assessment.statement_digest,
            proof_obligations=assessment.proof_obligations,
            counterexample_report=assessment.counterexample_report,
            formal_proof_status="ARTIFACT_RETAINED_VERIFICATION_REQUIRED",
            theorem_verified=False,
            limitations=assessment.limitations + (
                "The supplied checker_status is untrusted metadata; no proof checker was executed by this engine.",
            ),
        )
