"""Host-governed ResearchOS workflow with durable action-intent recovery.

Agent output is an untrusted proposal. Signed bytes do not establish identity,
trusted time, independent reproduction, or scientific truth. External human
approval and host authorization are separate mandatory gates. Action adapters
MUST enforce idempotency for the supplied key across process restarts.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from collections.abc import Callable, Mapping
from typing import Any

from imia.research_event_store import ResearchEventStore, event_digest
from imia.tect_controller import Controller
from imia.w27_1_signed_attestation import (
    create_signed_reproduction_attestation,
    verify_signed_reproduction_attestation,
)


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _seal(record: Mapping[str, Any], field: str) -> dict[str, Any]:
    result = dict(record)
    result[field] = hashlib.sha256(_canonical(result)).hexdigest()
    return result


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


class WorkflowBlocked(RuntimeError):
    """Raised when a mandatory assurance or governance gate fails."""


class ResearchOSVerticalWorkflow:
    """Compose agent proposal, signed evidence, gates, and recoverable action."""

    def __init__(
        self,
        *,
        event_store: ResearchEventStore,
        session_id: str,
        agent: Callable[[Mapping[str, Any]], Mapping[str, Any]],
        human_approval: Callable[[Mapping[str, Any]], Mapping[str, Any]],
        authorize: Callable[[Mapping[str, Any]], bool],
        execute_action: Callable[[str, Mapping[str, Any], str], Mapping[str, Any]],
        adapter_capabilities: Mapping[str, Any],
        verify_adapter_capabilities: Callable[[Mapping[str, Any]], bool],
        signing_key: Any,
        trusted_public_key: Any,
        key_id: str,
    ) -> None:
        if not isinstance(event_store, ResearchEventStore):
            raise TypeError("event_store must be a ResearchEventStore")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id is required")
        for name, callback in (
            ("agent", agent), ("human_approval", human_approval),
            ("authorize", authorize), ("execute_action", execute_action),
            ("verify_adapter_capabilities", verify_adapter_capabilities),
        ):
            if not callable(callback):
                raise TypeError(f"{name} must be callable")
        if not isinstance(key_id, str) or not key_id.strip():
            raise ValueError("key_id is required")
        if not isinstance(adapter_capabilities, Mapping):
            raise TypeError("adapter_capabilities must be a mapping")
        capability_snapshot = json.loads(_canonical(dict(adapter_capabilities)))
        required_capabilities = {
            "schema": "researchos.action-adapter-capabilities.v1",
            "adapter_id": str,
            "contract_version": str,
            "atomic_idempotency": bool,
            "original_result_replay": bool,
        }
        if any(
            key not in capability_snapshot
            or (expected is not str and type(capability_snapshot[key]) is not expected)
            or (expected is str and (not isinstance(capability_snapshot[key], str) or not capability_snapshot[key].strip()))
            for key, expected in required_capabilities.items()
        ):
            raise ValueError("adapter capability descriptor is incomplete or malformed")
        if capability_snapshot["schema"] != "researchos.action-adapter-capabilities.v1":
            raise ValueError("unsupported adapter capability descriptor schema")
        self.adapter_capabilities = capability_snapshot
        self.adapter_capability_digest = _digest(capability_snapshot)
        self.verify_adapter_capabilities = verify_adapter_capabilities
        self.store = event_store
        self.session_id = session_id
        self.agent = agent
        self.human_approval = human_approval
        self.authorize = authorize
        self.execute_action = execute_action
        self.signing_key = signing_key
        self.trusted_public_key = trusted_public_key
        self.key_id = key_id
        self.tect = Controller()

    def _record(
        self, event_type: str, payload: Mapping[str, Any], *, identity_suffix: str | None = None,
    ) -> dict[str, Any]:
        stable_payload = dict(payload)
        identity = f"{self.session_id}:{event_type}"
        if identity_suffix is not None:
            if not identity_suffix or ":" in identity_suffix:
                raise ValueError("identity_suffix must be a non-empty token")
            identity = f"{identity}:{identity_suffix}"
        stable_payload["atomic_identity"] = identity
        stable_payload["record_fingerprint"] = _digest(stable_payload)
        event = {
            "sequence": 0,
            "event_type": event_type,
            "payload": stable_payload,
            "previous_digest": "0" * 64,
        }
        event["event_digest"] = event_digest(event)
        stored, _replayed = self.store.append_event_once(self.session_id, event)
        return stored

    def _events(self) -> list[dict[str, Any]]:
        return self.store.read_events(self.session_id)

    def _event(self, event_type: str) -> dict[str, Any] | None:
        return next(
            (event for event in self._events() if event["event_type"] == event_type),
            None,
        )

    def record_unclassified_event(
        self,
        *,
        source: str,
        raw_event: Mapping[str, Any],
        diagnostic: str,
        commit_sha: str,
        artifact_digest: str | None = None,
        prior_state: Any = None,
        proposed_state: Any = None,
    ) -> dict[str, Any]:
        """Persist an unknown runtime event without guessing its taxonomy mapping."""
        if not isinstance(source, str) or not source.strip():
            raise ValueError("source is required")
        if not isinstance(raw_event, Mapping):
            raise TypeError("raw_event must be a mapping")
        if not isinstance(diagnostic, str) or not diagnostic.strip():
            raise ValueError("diagnostic is required")
        if not isinstance(commit_sha, str) or re.fullmatch(r"[0-9a-f]{40}", commit_sha) is None:
            raise ValueError("commit_sha must be a lowercase 40-character Git SHA")
        if artifact_digest is not None and (
            not isinstance(artifact_digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", artifact_digest) is None
        ):
            raise ValueError("artifact_digest must be a lowercase SHA-256 digest")
        try:
            snapshot = json.loads(_canonical({
                "source": source,
                "raw_event": dict(raw_event),
                "diagnostic": diagnostic,
                "commit_sha": commit_sha,
                "artifact_digest": artifact_digest,
                "prior_state": prior_state,
                "proposed_state": proposed_state,
            }))
            observation = {
                **snapshot,
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "clock_trust": "HOST_REPORTED_UNVERIFIED",
                "classification": "UNCLASSIFIED",
                "disposition": "INVESTIGATION_REQUIRED",
                "dependent_acceptance": "BLOCKED",
                "scientific_truth_established": False,
            }
            fingerprint = _digest(observation)
            return self._record(
                "UNCLASSIFIED_EVENT_RECORDED",
                {**observation, "observation_fingerprint": fingerprint},
                identity_suffix=fingerprint,
            )
        except Exception as exc:
            raise WorkflowBlocked(
                "unclassified event evidence could not be durably recorded; dependent execution blocked"
            ) from exc

    def _enforce_adapter_capability_contract(self) -> None:
        """Require host policy to attest atomic deduplication and original-result replay."""
        current_digest = _digest(self.adapter_capabilities)
        if current_digest != self.adapter_capability_digest:
            raise WorkflowBlocked(
                "adapter capability descriptor changed after initialization; execution blocked"
            )
        prior = self._event("ACTION_ADAPTER_CAPABILITY_VERIFIED")
        if prior is not None and prior["payload"].get(
            "adapter_capability_digest"
        ) != current_digest:
            self._record(
                "ACTION_ADAPTER_CAPABILITY_REJECTED",
                {
                    "adapter_capability_digest": current_digest,
                    "reason": "descriptor_changed_across_recovery",
                },
                identity_suffix=current_digest[:16],
            )
            raise WorkflowBlocked(
                "adapter capability descriptor changed across recovery; manual reconciliation required"
            )
        try:
            verified = self.verify_adapter_capabilities(dict(self.adapter_capabilities))
        except Exception as exc:
            self._record(
                "ACTION_ADAPTER_CAPABILITY_REJECTED",
                {
                    "adapter_capability_digest": self.adapter_capability_digest,
                    "reason": "host_capability_verifier_exception",
                    "exception_type": type(exc).__name__,
                },
                identity_suffix=self.adapter_capability_digest[:16],
            )
            raise WorkflowBlocked(
                "host adapter capability verification failed; action execution blocked"
            ) from exc
        if verified is not True:
            self._record(
                "ACTION_ADAPTER_CAPABILITY_REJECTED",
                {
                    "adapter_capability_digest": self.adapter_capability_digest,
                    "reason": "host_policy_did_not_attest_required_capabilities",
                },
                identity_suffix=self.adapter_capability_digest[:16],
            )
            raise WorkflowBlocked(
                "adapter lacks host-verified atomic idempotency and original-result replay; manual reconciliation required"
            )
        if (
            self.adapter_capabilities["atomic_idempotency"] is not True
            or self.adapter_capabilities["original_result_replay"] is not True
        ):
            self._record(
                "ACTION_ADAPTER_CAPABILITY_REJECTED",
                {
                    "adapter_capability_digest": self.adapter_capability_digest,
                    "reason": "required_capability_absent",
                },
                identity_suffix=self.adapter_capability_digest[:16],
            )
            raise WorkflowBlocked(
                "adapter does not declare required idempotency/replay capabilities"
            )
        self._record(
            "ACTION_ADAPTER_CAPABILITY_VERIFIED",
            {
                "adapter_capability_digest": self.adapter_capability_digest,
                "adapter_id": self.adapter_capabilities["adapter_id"],
                "contract_version": self.adapter_capabilities["contract_version"],
                "atomic_idempotency": True,
                "original_result_replay": True,
                "host_policy_verified": True,
            },
        )

    def _next_action_attempt(self, expected_idempotency_key: str) -> int:
        """Validate the attempt ledger, including the pre-attempt-number legacy form."""
        intents: dict[int, tuple[str, bool]] = {}
        outcomes: dict[int, tuple[str, bool]] = {}
        for event in self._events():
            event_type = event["event_type"]
            if event_type not in {"ACTION_INTENT_RECORDED", "ACTION_OUTCOME_UNKNOWN"}:
                continue
            payload = event["payload"]
            legacy = "attempt_number" not in payload
            number = payload.get("attempt_number", 1)
            identity = payload.get("atomic_identity")
            if isinstance(number, bool) or not isinstance(number, int) or number < 1:
                raise WorkflowBlocked("persisted action attempt number is malformed")
            ledger = intents if event_type == "ACTION_INTENT_RECORDED" else outcomes
            if number in ledger:
                raise WorkflowBlocked("persisted action attempt number is duplicated")
            if not isinstance(identity, str) or not identity:
                raise WorkflowBlocked("persisted action attempt identity is malformed")
            if legacy:
                expected_legacy_identity = f"{self.session_id}:{event_type}"
                if number != 1 or identity != expected_legacy_identity:
                    raise WorkflowBlocked("legacy action attempt identity is malformed")
            else:
                expected_identity = (
                    f"{self.session_id}:{event_type}:attempt-{number:06d}"
                )
                if identity != expected_identity:
                    raise WorkflowBlocked("persisted action attempt identity is malformed")
            if payload.get("idempotency_key") != expected_idempotency_key:
                raise WorkflowBlocked("persisted action idempotency key changed across attempts")
            ledger[number] = (identity, legacy)
        expected = set(range(1, len(intents) + 1))
        if set(intents) != expected:
            raise WorkflowBlocked("persisted action attempt sequence has a gap")
        for number, (identity, legacy) in outcomes.items():
            intent = intents.get(number)
            if intent is None:
                raise WorkflowBlocked(
                    "uncertain outcome does not match its durable action intent"
                )
            intent_identity, intent_legacy = intent
            if legacy:
                if not intent_legacy or identity != (
                    f"{self.session_id}:ACTION_OUTCOME_UNKNOWN"
                ):
                    raise WorkflowBlocked("legacy uncertain outcome does not match its intent")
            else:
                intent_attempt = intent_identity.rsplit(":", 1)[-1]
                outcome_attempt = identity.rsplit(":", 1)[-1]
                if intent_legacy or intent_attempt != outcome_attempt:
                    raise WorkflowBlocked(
                        "uncertain outcome does not match its durable action intent"
                    )
        return len(intents) + 1

    def run(self, request: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping) or not request:
            raise ValueError("request must be a non-empty mapping")
        request_snapshot = json.loads(_canonical(dict(request)))
        request_digest = _digest(request_snapshot)

        integrity = self.store.verify(self.session_id)
        if integrity.get("valid") is not True:
            raise WorkflowBlocked("event history failed integrity verification; recovery quarantined")

        existing = self._events()
        if any(event["event_type"] == "UNCLASSIFIED_EVENT_RECORDED" for event in existing):
            raise WorkflowBlocked(
                "session has an unclassified runtime event; investigation and governed disposition required"
            )
        if existing and existing[0]["payload"].get("request_digest") != request_digest:
            raise WorkflowBlocked("session identity is already bound to another request")

        completed = self._event("ACTION_COMPLETED")
        if completed is not None:
            if completed["payload"].get("request_digest") != request_digest:
                raise WorkflowBlocked("session already completed for a different request")
            return {
                "status": "COMPLETED_REPLAY",
                "session_id": self.session_id,
                "action_result": completed["payload"]["action_result"],
                "event_count": len(self._events()),
                "audit_valid": True,
                "scientific_truth_established": False,
            }

        self._record("REQUEST_ACCEPTED", {
            "request": request_snapshot, "request_digest": request_digest,
        })

        proposal_event = self._event("AGENT_PROPOSAL_RECORDED")
        if proposal_event is None:
            raw_proposal = self.agent(request_snapshot)
            if not isinstance(raw_proposal, Mapping):
                raise WorkflowBlocked("agent must return a mapping proposal")
            proposal = json.loads(_canonical(dict(raw_proposal)))
        else:
            proposal = proposal_event["payload"].get("proposal")
            if not isinstance(proposal, dict):
                raise WorkflowBlocked("persisted agent proposal is malformed")

        action = proposal.get("action")
        action_payload = proposal.get("payload")
        statement = proposal.get("claim")
        if (
            not isinstance(action, str) or not action.strip()
            or not isinstance(action_payload, dict)
            or not isinstance(statement, str) or not statement.strip()
        ):
            raise WorkflowBlocked("agent proposal requires claim, action, and object payload")
        proposal_digest = _digest(proposal)
        self._record("AGENT_PROPOSAL_RECORDED", {
            "request_digest": request_digest,
            "proposal": proposal,
            "proposal_digest": proposal_digest,
            "status": "PROPOSED_NOT_EXECUTED",
        })

        self.tect.propose(self.session_id, statement, "agent-proposal")
        self.tect.transition(
            self.session_id, "under_review", "tect-controller",
            "Proposal awaits evidence and governance review.",
        )
        self._record("TECT_REVIEW_RECORDED", {
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "tect_status": self.tect.claim(self.session_id)["status"],
            "epistemic_disposition": "UNDER_REVIEW",
        })

        snapshot = _seal({
            "schema": "researchos.vertical-workflow.environment.v1",
            "runtime": {"python": "host-declared"},
            "session_id": self.session_id,
        }, "snapshot_sha256")
        execution_evidence = _seal({
            "schema": "researchos.vertical-workflow.proposal-evidence.v1",
            "package_sha256": proposal_digest,
            "release_id": "proposal-only",
            "manifest_sha256": _digest(snapshot),
            "evaluation_sha256": _digest({
                "request_digest": request_digest,
                "proposal_digest": proposal_digest,
            }),
            "outcome": "proposal_recorded_not_executed",
            "exit_code": 0,
        }, "evidence_sha256")
        attestation = create_signed_reproduction_attestation(
            environment_snapshot=snapshot,
            execution_evidence=execution_evidence,
            private_key=self.signing_key,
            key_id=self.key_id,
        )
        verification = verify_signed_reproduction_attestation(
            attestation=attestation,
            environment_snapshot=snapshot,
            execution_evidence=execution_evidence,
            trusted_public_key=self.trusted_public_key,
            expected_key_id=self.key_id,
        )
        if not verification["valid"]:
            raise WorkflowBlocked("signed proposal attestation failed verification")
        attestation_digest = attestation["attestation_sha256"]
        self._record("SIGNED_EVIDENCE_VERIFIED", {
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "attestation_digest": attestation_digest,
            "signature_valid": True,
            "scientific_truth_established": False,
            "independent_reproduction_established": False,
        })

        approval_event = self._event("HUMAN_APPROVAL_RECORDED")
        if approval_event is None:
            raw_approval = self.human_approval({
                "session_id": self.session_id,
                "request_digest": request_digest,
                "proposal_digest": proposal_digest,
                "action": action,
                "payload": action_payload,
                "attestation_digest": attestation_digest,
            })
            if not isinstance(raw_approval, Mapping):
                raise WorkflowBlocked("human approval callback returned no approval record")
            approval = json.loads(_canonical(dict(raw_approval)))
        else:
            approval = approval_event["payload"].get("approval")
            if not isinstance(approval, dict):
                raise WorkflowBlocked("persisted approval record is malformed")

        if (
            approval.get("approved") is not True
            or approval.get("request_digest") != request_digest
            or approval.get("proposal_digest") != proposal_digest
            or approval.get("action") != action
            or not isinstance(approval.get("actor"), str)
            or not approval["actor"].strip()
            or not isinstance(approval.get("approval_id"), str)
            or not approval["approval_id"].strip()
        ):
            self._record("HUMAN_APPROVAL_DENIED", {
                "request_digest": request_digest,
                "proposal_digest": proposal_digest,
            })
            raise WorkflowBlocked("human approval is missing, denied, or not bound to this action")
        self._record("HUMAN_APPROVAL_RECORDED", {
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "approval": approval,
            "approval_digest": _digest(approval),
        })

        authorization = {
            "session_id": self.session_id,
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "action": action,
            "approval": approval,
            "attestation_digest": attestation_digest,
        }
        # Authorization is deliberately re-evaluated on every attempt/restart.
        if self.authorize(authorization) is not True:
            self._record("HOST_AUTHORIZATION_DENIED", {
                "request_digest": request_digest,
                "proposal_digest": proposal_digest,
                "approval_digest": _digest(approval),
            })
            raise WorkflowBlocked("host authorization callback denied the action")
        self._record("HOST_AUTHORIZATION_GRANTED", {
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "approval_digest": _digest(approval),
        })

        self._enforce_adapter_capability_contract()

        idempotency_key = _digest({
            "session_id": self.session_id,
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "action": action,
        })
        # Each retry has its own audit identity; the external idempotency key stays stable.
        attempt_number = self._next_action_attempt(idempotency_key)
        attempt_identity = f"attempt-{attempt_number:06d}"
        # Durable intent is committed before crossing the external side-effect boundary.
        self._record("ACTION_INTENT_RECORDED", {
            "attempt_number": attempt_number,
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "action": action,
            "idempotency_key": idempotency_key,
            "approval_digest": _digest(approval),
            "authorization_revalidated": True,
        }, identity_suffix=attempt_identity)
        failure_stage = "adapter_invocation"
        try:
            raw_result = self.execute_action(action, action_payload, idempotency_key)
            failure_stage = "result_validation"
            if not isinstance(raw_result, Mapping):
                raise TypeError("action adapter result must be a mapping")
            result = json.loads(_canonical(dict(raw_result)))
        except Exception as exc:
            # A caught adapter or result-validation failure leaves the external
            # effect uncertain. A hard crash may leave only the durable intent.
            self._record("ACTION_OUTCOME_UNKNOWN", {
                "attempt_number": attempt_number,
                "request_digest": request_digest,
                "proposal_digest": proposal_digest,
                "action": action,
                "idempotency_key": idempotency_key,
                "failure_stage": failure_stage,
                "exception_type": type(exc).__name__,
            }, identity_suffix=attempt_identity)
            raise WorkflowBlocked(
                "action outcome is uncertain; retry requires adapter idempotency"
            ) from exc
        self._record("ACTION_COMPLETED", {
            "attempt_number": attempt_number,
            "request_digest": request_digest,
            "proposal_digest": proposal_digest,
            "action": action,
            "idempotency_key": idempotency_key,
            "action_result": result,
            "tect_status": self.tect.claim(self.session_id)["status"],
            "scientific_truth_established": False,
        })
        final_events = self._events()
        return {
            "status": "COMPLETED",
            "session_id": self.session_id,
            "action_result": result,
            "event_count": len(final_events),
            "audit_valid": self.store.verify(self.session_id)["valid"],
            "tect_status": self.tect.claim(self.session_id)["status"],
            "scientific_truth_established": False,
        }
