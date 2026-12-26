"""W9.1j abstract key-trust state-machine reference model tests.

This module is a conformance oracle for transition semantics only. It does not
implement cryptography, persistence, a remote witness, production key custody,
or the W27.5/W27.6 protocol.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class State(str, Enum):
    UNINITIALIZED = "UNINITIALIZED"
    TRUSTED = "TRUSTED"
    DEGRADED = "DEGRADED"
    QUARANTINED = "QUARANTINED"
    RECOVERY_REQUIRED = "RECOVERY_REQUIRED"


class TransitionError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Proposal:
    request_id: str
    domain: str
    version: int
    predecessor_digest: str
    digest: str
    signer_role: str = "transition"
    signature_valid: bool = True
    independent_approvals: int = 2
    new_key_self_authorized: bool = False
    recovery_authorized: bool = False
    witness_available: bool = True


@dataclass
class ReferenceVerifier:
    """Small deterministic model; booleans stand in for verified evidence."""

    expected_domain: str
    required_approvals: int = 2
    state: State = State.UNINITIALIZED
    version: int | None = None
    digest: str | None = None
    history: dict[int, str] = field(default_factory=dict)
    # Store the complete immutable fixture. Equality therefore binds every
    # proposal field, not merely the policy digest and trust domain.
    requests: dict[str, Proposal] = field(default_factory=dict)
    lineage: int = 0

    def bootstrap(self, *, digest: str, independently_authenticated: bool) -> None:
        if self.state is not State.UNINITIALIZED:
            raise TransitionError("BOOTSTRAP_ALREADY_INITIALIZED")
        if not independently_authenticated:
            self.state = State.QUARANTINED
            raise TransitionError("GENESIS_AUTHORITY_REQUIRED")
        if not digest:
            self.state = State.QUARANTINED
            raise TransitionError("INVALID_DIGEST")
        self.version, self.digest = 0, digest
        self.history[0] = digest
        self.state = State.TRUSTED

    def mark_authority_compromised(self) -> None:
        if self.state is not State.TRUSTED:
            raise TransitionError("NOT_IN_TRUSTED_STATE")
        self.state = State.RECOVERY_REQUIRED

    def mark_witness_unavailable(self) -> None:
        if self.state is State.TRUSTED:
            self.state = State.DEGRADED

    def reconcile_witness(self, *, observed_version: int, observed_digest: str) -> None:
        if self.state is not State.DEGRADED:
            raise TransitionError("NOT_DEGRADED")
        if (observed_version, observed_digest) != (self.version, self.digest):
            self.state = State.QUARANTINED
            raise TransitionError("POLICY_HEAD_MISMATCH")
        self.state = State.TRUSTED

    def apply(self, proposal: Proposal) -> str:
        if self.state is State.RECOVERY_REQUIRED:
            return self._recover(proposal)
        if self.state is State.DEGRADED:
            raise TransitionError("WITNESS_UNAVAILABLE")
        if self.state is not State.TRUSTED:
            raise TransitionError("VERIFIER_NOT_TRUSTED")

        prior = self.requests.get(proposal.request_id)
        if prior is not None:
            if prior == proposal:
                return "NO_OP"
            self.state = State.QUARANTINED
            raise TransitionError("REPLAY_CONTENT_MISMATCH")

        self._validate_common(proposal)
        existing = self.history.get(proposal.version)
        if existing is not None and existing != proposal.digest:
            self.state = State.QUARANTINED
            raise TransitionError("VERSION_FORK")
        if proposal.version != self.version + 1:
            self.state = State.QUARANTINED
            raise TransitionError("VERSION_NOT_EXACT_SUCCESSOR")
        if proposal.predecessor_digest != self.digest:
            raise TransitionError("STALE_PREDECESSOR")
        if proposal.signer_role != "transition":
            self.state = State.QUARANTINED
            raise TransitionError("KEY_ROLE_DENIED")
        if proposal.new_key_self_authorized:
            self.state = State.QUARANTINED
            raise TransitionError("SELF_AUTHORIZATION")
        if proposal.independent_approvals < self.required_approvals:
            raise TransitionError("APPROVAL_THRESHOLD_NOT_MET")
        if not proposal.witness_available:
            self.state = State.DEGRADED
            raise TransitionError("WITNESS_UNAVAILABLE")

        self.version, self.digest = proposal.version, proposal.digest
        self.history[self.version] = self.digest
        self.requests[proposal.request_id] = proposal
        return "COMMITTED"

    def _validate_common(self, proposal: Proposal) -> None:
        if proposal.domain != self.expected_domain:
            self.state = State.QUARANTINED
            raise TransitionError("DOMAIN_MISMATCH")
        if not proposal.signature_valid:
            self.state = State.QUARANTINED
            raise TransitionError("SIGNATURE_INVALID")
        if not proposal.digest or not proposal.request_id:
            self.state = State.QUARANTINED
            raise TransitionError("INVALID_PROPOSAL")

    def _recover(self, proposal: Proposal) -> str:
        # Request IDs remain globally replay-bound across lineage changes.
        prior = self.requests.get(proposal.request_id)
        if prior is not None:
            if prior == proposal:
                return "NO_OP"
            self.state = State.QUARANTINED
            raise TransitionError("REPLAY_CONTENT_MISMATCH")

        if not proposal.recovery_authorized:
            raise TransitionError("RECOVERY_AUTHORITY_REQUIRED")
        if proposal.domain != self.expected_domain or not proposal.signature_valid:
            self.state = State.QUARANTINED
            raise TransitionError("RECOVERY_EVIDENCE_INVALID")
        if not proposal.witness_available:
            raise TransitionError("WITNESS_UNAVAILABLE")
        if not proposal.request_id or not proposal.digest:
            self.state = State.QUARANTINED
            raise TransitionError("INVALID_PROPOSAL")
        # Validate the complete recovery proposal before mutating the policy
        # head. Recovery deliberately starts a new lineage; it does not claim
        # that the ordinary policy chain remained trustworthy during compromise.
        self.lineage += 1
        self.version, self.digest = 0, proposal.digest
        self.history = {0: proposal.digest}
        self.requests[proposal.request_id] = proposal
        self.state = State.TRUSTED
        return "RECOVERED_NEW_LINEAGE"


def _verifier() -> ReferenceVerifier:
    verifier = ReferenceVerifier(expected_domain="anchor-domain-A")
    verifier.bootstrap(digest="genesis", independently_authenticated=True)
    return verifier


def _proposal(verifier: ReferenceVerifier, **changes) -> Proposal:
    values = {
        "request_id": "request-1",
        "domain": verifier.expected_domain,
        "version": verifier.version + 1,
        "predecessor_digest": verifier.digest,
        "digest": "policy-1",
    }
    values.update(changes)
    return Proposal(**values)


def test_genesis_requires_independent_bootstrap():
    verifier = ReferenceVerifier(expected_domain="anchor-domain-A")
    try:
        verifier.bootstrap(digest="genesis", independently_authenticated=False)
    except TransitionError as exc:
        assert exc.code == "GENESIS_AUTHORITY_REQUIRED"
    else:
        raise AssertionError("unauthenticated genesis was accepted")
    assert verifier.state is State.QUARANTINED


def test_valid_successor_advances_exactly_one_policy_version():
    verifier = _verifier()
    assert verifier.apply(_proposal(verifier)) == "COMMITTED"
    assert (verifier.version, verifier.digest) == (1, "policy-1")
    assert verifier.history == {0: "genesis", 1: "policy-1"}


def test_exact_replay_is_no_op_and_does_not_advance_head():
    verifier = _verifier()
    proposal = _proposal(verifier)
    assert verifier.apply(proposal) == "COMMITTED"
    assert verifier.apply(proposal) == "NO_OP"
    assert verifier.version == 1
    assert len(verifier.requests) == 1


def test_request_id_reuse_with_any_changed_proposal_field_quarantines():
    changes = (
        {"digest": "different"},
        {"version": 2},
        {"predecessor_digest": "different-predecessor"},
        {"signer_role": "receipt"},
        {"independent_approvals": 99},
        {"signature_valid": False},
        {"witness_available": False},
        {"new_key_self_authorized": True},
    )
    for change in changes:
        verifier = _verifier()
        proposal = _proposal(verifier)
        verifier.apply(proposal)
        altered = Proposal(**{**proposal.__dict__, **change})
        try:
            verifier.apply(altered)
        except TransitionError as exc:
            assert exc.code == "REPLAY_CONTENT_MISMATCH"
        else:
            raise AssertionError(f"altered replay accepted: {change}")
        assert verifier.state is State.QUARANTINED


def test_conflicting_digest_for_an_already_used_version_is_a_fork():
    verifier = _verifier()
    verifier.apply(_proposal(verifier))
    fork = _proposal(
        verifier,
        request_id="fork-request",
        version=1,
        predecessor_digest="genesis",
        digest="conflicting-policy-1",
    )
    try:
        verifier.apply(fork)
    except TransitionError as exc:
        assert exc.code == "VERSION_FORK"
    else:
        raise AssertionError("same-version conflicting digest was accepted")
    assert verifier.state is State.QUARANTINED
    assert (verifier.version, verifier.digest) == (1, "policy-1")


def test_wrong_domain_and_invalid_signature_fail_closed():
    for changes, expected in (
        ({"domain": "other-domain"}, "DOMAIN_MISMATCH"),
        ({"signature_valid": False}, "SIGNATURE_INVALID"),
    ):
        verifier = _verifier()
        try:
            verifier.apply(_proposal(verifier, **changes))
        except TransitionError as exc:
            assert exc.code == expected
        else:
            raise AssertionError(f"{expected} proposal was accepted")
        assert verifier.state is State.QUARANTINED


def test_wrong_role_and_self_authorization_are_rejected():
    for changes, expected in (
        ({"signer_role": "receipt"}, "KEY_ROLE_DENIED"),
        ({"new_key_self_authorized": True}, "SELF_AUTHORIZATION"),
    ):
        verifier = _verifier()
        try:
            verifier.apply(_proposal(verifier, **changes))
        except TransitionError as exc:
            assert exc.code == expected
        else:
            raise AssertionError(f"{expected} proposal was accepted")
        assert verifier.state is State.QUARANTINED


def test_independent_approval_threshold_is_required():
    verifier = _verifier()
    try:
        verifier.apply(_proposal(verifier, independent_approvals=1))
    except TransitionError as exc:
        assert exc.code == "APPROVAL_THRESHOLD_NOT_MET"
    else:
        raise AssertionError("insufficient approvals were accepted")
    assert verifier.version == 0


def test_stale_predecessor_does_not_advance_head():
    verifier = _verifier()
    try:
        verifier.apply(_proposal(verifier, predecessor_digest="stale"))
    except TransitionError as exc:
        assert exc.code == "STALE_PREDECESSOR"
    else:
        raise AssertionError("stale predecessor was accepted")
    assert verifier.version == 0
    assert verifier.digest == "genesis"


def test_witness_outage_degrades_and_matching_reconciliation_restores_trust():
    verifier = _verifier()
    try:
        verifier.apply(_proposal(verifier, witness_available=False))
    except TransitionError as exc:
        assert exc.code == "WITNESS_UNAVAILABLE"
    else:
        raise AssertionError("proposal committed without witness")
    assert verifier.state is State.DEGRADED
    verifier.reconcile_witness(observed_version=0, observed_digest="genesis")
    assert verifier.state is State.TRUSTED
    assert verifier.version == 0


def test_mismatched_witness_head_quarantines():
    verifier = _verifier()
    verifier.mark_witness_unavailable()
    try:
        verifier.reconcile_witness(observed_version=4, observed_digest="fork")
    except TransitionError as exc:
        assert exc.code == "POLICY_HEAD_MISMATCH"
    else:
        raise AssertionError("conflicting witness head was accepted")
    assert verifier.state is State.QUARANTINED


def test_recovery_requires_independent_authority_and_starts_new_lineage():
    verifier = _verifier()
    verifier.mark_authority_compromised()
    try:
        verifier.apply(_proposal(verifier, recovery_authorized=False))
    except TransitionError as exc:
        assert exc.code == "RECOVERY_AUTHORITY_REQUIRED"
    else:
        raise AssertionError("ordinary authority recovered itself")

    recovery = _proposal(
        verifier,
        request_id="recovery-1",
        digest="recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(recovery) == "RECOVERED_NEW_LINEAGE"
    assert verifier.state is State.TRUSTED
    assert verifier.lineage == 1
    assert verifier.version == 0
    assert verifier.digest == "recovery-genesis"
    assert verifier.history == {0: "recovery-genesis"}


def test_invalid_recovery_proposals_do_not_partially_advance_lineage():
    for changes in ({"request_id": ""}, {"digest": ""}):
        verifier = _verifier()
        verifier.mark_authority_compromised()
        before = (
            verifier.lineage,
            verifier.version,
            verifier.digest,
            dict(verifier.history),
            dict(verifier.requests),
        )
        try:
            verifier.apply(
                _proposal(
                    verifier,
                    **{
                        "request_id": "recovery-invalid",
                        "digest": "recovery-genesis",
                        "recovery_authorized": True,
                        **changes,
                    },
                )
            )
        except TransitionError as exc:
            assert exc.code == "INVALID_PROPOSAL"
        else:
            raise AssertionError("invalid recovery proposal was accepted")
        assert verifier.state is State.QUARANTINED
        assert (
            verifier.lineage,
            verifier.version,
            verifier.digest,
            verifier.history,
            verifier.requests,
        ) == before


def test_recovery_rejections_preserve_policy_head_and_lineage():
    cases = (
        (
            {"recovery_authorized": False},
            "RECOVERY_AUTHORITY_REQUIRED",
            State.RECOVERY_REQUIRED,
        ),
        (
            {"domain": "foreign-domain", "recovery_authorized": True},
            "RECOVERY_EVIDENCE_INVALID",
            State.QUARANTINED,
        ),
        (
            {"signature_valid": False, "recovery_authorized": True},
            "RECOVERY_EVIDENCE_INVALID",
            State.QUARANTINED,
        ),
        (
            {"witness_available": False, "recovery_authorized": True},
            "WITNESS_UNAVAILABLE",
            State.RECOVERY_REQUIRED,
        ),
    )
    for index, (changes, expected_error, expected_state) in enumerate(cases):
        verifier = _verifier()
        verifier.apply(_proposal(verifier, digest="ordinary-successor"))
        verifier.mark_authority_compromised()
        before = (
            verifier.lineage,
            verifier.version,
            verifier.digest,
            dict(verifier.history),
            dict(verifier.requests),
        )
        proposal = _proposal(
            verifier,
            request_id=f"recovery-rejected-{index}",
            digest=f"recovery-candidate-{index}",
            recovery_authorized=True,
        )
        proposal = Proposal(**{**proposal.__dict__, **changes})
        try:
            verifier.apply(proposal)
        except TransitionError as exc:
            assert exc.code == expected_error
        else:
            raise AssertionError(f"recovery rejection bypassed: {expected_error}")
        assert verifier.state is expected_state
        assert (
            verifier.lineage,
            verifier.version,
            verifier.digest,
            verifier.history,
            verifier.requests,
        ) == before


def test_seeded_transition_sequences_preserve_reference_invariants():
    """Explore deterministic mixed commit/replay/rejection sequences."""
    import random

    for seed in range(20):
        rng = random.Random(seed)
        verifier = _verifier()
        previous_version = verifier.version
        for step in range(40):
            before = (verifier.version, verifier.digest, dict(verifier.history))
            request_id = f"seed-{seed}-request-{step}"
            proposal = _proposal(
                verifier,
                request_id=request_id,
                digest=f"seed-{seed}-policy-{step}",
            )
            operation = rng.choice(("commit", "commit", "replay", "stale"))
            if operation == "stale":
                proposal = Proposal(
                    **{
                        **proposal.__dict__,
                        "predecessor_digest": f"stale-{seed}-{step}",
                    }
                )
                try:
                    verifier.apply(proposal)
                except TransitionError as exc:
                    assert exc.code == "STALE_PREDECESSOR"
                else:
                    raise AssertionError("stale predecessor was accepted")
                assert (verifier.version, verifier.digest, verifier.history) == before
            else:
                assert verifier.apply(proposal) == "COMMITTED"
                committed_head = (verifier.version, verifier.digest)
                if operation == "replay":
                    assert verifier.apply(proposal) == "NO_OP"
                    assert (verifier.version, verifier.digest) == committed_head

            assert verifier.state is State.TRUSTED
            assert verifier.version >= previous_version
            assert verifier.history[verifier.version] == verifier.digest
            assert sorted(verifier.history) == list(range(verifier.version + 1))
            assert len(set(verifier.history.values())) == len(verifier.history)
            previous_version = verifier.version


def test_seeded_rejected_proposals_never_advance_policy_head():
    """Malformed, under-authorized, and witness-blocked proposals fail closed."""
    import random

    mutations = (
        ({"domain": "foreign-domain"}, "DOMAIN_MISMATCH", State.QUARANTINED),
        ({"signature_valid": False}, "SIGNATURE_INVALID", State.QUARANTINED),
        ({"independent_approvals": 1}, "APPROVAL_THRESHOLD_NOT_MET", State.TRUSTED),
        ({"new_key_self_authorized": True}, "SELF_AUTHORIZATION", State.QUARANTINED),
        ({"witness_available": False}, "WITNESS_UNAVAILABLE", State.DEGRADED),
    )
    for seed in range(10):
        rng = random.Random(seed)
        for index in rng.sample(range(len(mutations)), len(mutations)):
            changes, expected_error, expected_state = mutations[index]
            verifier = _verifier()
            before = (verifier.version, verifier.digest, dict(verifier.history))
            proposal = _proposal(verifier, request_id=f"reject-{seed}-{index}", **changes)
            try:
                verifier.apply(proposal)
            except TransitionError as exc:
                assert exc.code == expected_error
            else:
                raise AssertionError(f"invalid proposal accepted: {expected_error}")
            assert (verifier.version, verifier.digest, verifier.history) == before
            assert verifier.state is expected_state



def test_recovery_replay_after_new_lineage_successor_is_idempotent():
    verifier = _verifier()
    verifier.apply(_proposal(verifier, digest="ordinary-successor"))
    verifier.mark_authority_compromised()
    recovery = _proposal(
        verifier,
        request_id="recovery-replay-1",
        digest="recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(recovery) == "RECOVERED_NEW_LINEAGE"

    successor = _proposal(
        verifier,
        request_id="post-recovery-successor",
        digest="recovery-successor",
    )
    assert verifier.apply(successor) == "COMMITTED"
    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)

    # A delayed duplicate recovery request must not roll the new lineage back.
    assert verifier.apply(recovery) == "NO_OP"
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests
    assert verifier.history == {0: "recovery-genesis", 1: "recovery-successor"}


def test_recovery_request_id_reuse_with_changed_payload_quarantines_without_mutation():
    verifier = _verifier()
    verifier.apply(_proposal(verifier, digest="ordinary-successor"))
    verifier.mark_authority_compromised()
    recovery = _proposal(
        verifier,
        request_id="recovery-payload-binding",
        digest="recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(recovery) == "RECOVERED_NEW_LINEAGE"
    assert verifier.apply(
        _proposal(verifier, request_id="post-recovery-successor", digest="recovery-successor")
    ) == "COMMITTED"

    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)
    altered_recovery = Proposal(**{**recovery.__dict__, "digest": "attacker-substituted-genesis"})

    try:
        verifier.apply(altered_recovery)
    except TransitionError as exc:
        assert exc.code == "REPLAY_CONTENT_MISMATCH"
    else:
        raise AssertionError("recovery request ID reuse with altered payload was accepted")

    assert verifier.state is State.QUARANTINED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests
    assert verifier.history == {0: "recovery-genesis", 1: "recovery-successor"}


def test_old_recovery_request_cannot_be_replayed_after_a_later_recovery_lineage():
    verifier = _verifier()

    def recover(request_id: str, digest: str) -> Proposal:
        verifier.mark_authority_compromised()
        proposal = _proposal(
            verifier,
            request_id=request_id,
            digest=digest,
            recovery_authorized=True,
        )
        assert verifier.apply(proposal) == "RECOVERED_NEW_LINEAGE"
        return proposal

    first_recovery = recover("recovery-epoch-1", "recovery-genesis-1")
    assert verifier.apply(
        _proposal(verifier, request_id="epoch-1-successor", digest="epoch-1-policy")
    ) == "COMMITTED"
    second_recovery = recover("recovery-epoch-2", "recovery-genesis-2")
    assert verifier.lineage == 2
    assert verifier.apply(
        _proposal(verifier, request_id="epoch-2-successor", digest="epoch-2-policy")
    ) == "COMMITTED"

    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)
    assert verifier.apply(first_recovery) == "NO_OP"
    assert verifier.apply(second_recovery) == "NO_OP"
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests
    assert verifier.history == {0: "recovery-genesis-2", 1: "epoch-2-policy"}


def test_pre_recovery_commit_replay_after_new_lineage_is_idempotent():
    verifier = _verifier()
    ordinary = _proposal(
        verifier,
        request_id="ordinary-before-compromise",
        digest="ordinary-successor",
    )
    assert verifier.apply(ordinary) == "COMMITTED"
    verifier.mark_authority_compromised()

    recovery = _proposal(
        verifier,
        request_id="recovery-after-ordinary",
        digest="recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(recovery) == "RECOVERED_NEW_LINEAGE"
    successor = _proposal(
        verifier,
        request_id="post-recovery-successor",
        digest="recovery-successor",
    )
    assert verifier.apply(successor) == "COMMITTED"

    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)
    assert verifier.apply(ordinary) == "NO_OP"
    assert verifier.state is State.TRUSTED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests
    assert verifier.history == {0: "recovery-genesis", 1: "recovery-successor"}


def test_pre_recovery_request_id_reuse_with_changed_payload_quarantines():
    verifier = _verifier()
    ordinary = _proposal(
        verifier,
        request_id="ordinary-before-compromise-altered",
        digest="ordinary-successor",
    )
    assert verifier.apply(ordinary) == "COMMITTED"
    verifier.mark_authority_compromised()

    recovery = _proposal(
        verifier,
        request_id="recovery-after-ordinary-altered",
        digest="recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(recovery) == "RECOVERED_NEW_LINEAGE"
    successor = _proposal(
        verifier,
        request_id="post-recovery-successor-altered",
        digest="recovery-successor",
    )
    assert verifier.apply(successor) == "COMMITTED"

    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)
    altered = Proposal(**{**ordinary.__dict__, "digest": "substituted-old-policy"})
    try:
        verifier.apply(altered)
    except TransitionError as exc:
        assert exc.code == "REPLAY_CONTENT_MISMATCH"
    else:
        raise AssertionError("pre-recovery request ID reuse with changed payload was accepted")

    assert verifier.state is State.QUARANTINED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests
    assert verifier.history == {0: "recovery-genesis", 1: "recovery-successor"}


def test_prior_recovery_replay_does_not_clear_a_new_recovery_required_state():
    verifier = _verifier()
    verifier.mark_authority_compromised()
    first_recovery = _proposal(
        verifier,
        request_id="recovery-before-second-compromise",
        digest="first-recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(first_recovery) == "RECOVERED_NEW_LINEAGE"
    assert verifier.apply(
        _proposal(verifier, request_id="first-lineage-successor", digest="first-policy")
    ) == "COMMITTED"

    verifier.mark_authority_compromised()
    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)

    # A historical exact replay is idempotent, but cannot re-authorize trust
    # after a subsequent compromise.
    assert verifier.apply(first_recovery) == "NO_OP"
    assert verifier.state is State.RECOVERY_REQUIRED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests

    altered = Proposal(**{**first_recovery.__dict__, "digest": "substituted-genesis"})
    try:
        verifier.apply(altered)
    except TransitionError as exc:
        assert exc.code == "REPLAY_CONTENT_MISMATCH"
    else:
        raise AssertionError("altered historical recovery replay was accepted")

    assert verifier.state is State.QUARANTINED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests


def test_pre_recovery_commit_replay_does_not_clear_a_new_recovery_required_state():
    verifier = _verifier()
    ordinary = _proposal(
        verifier,
        request_id="ordinary-before-repeated-compromise",
        digest="ordinary-successor",
    )
    assert verifier.apply(ordinary) == "COMMITTED"

    verifier.mark_authority_compromised()
    recovery = _proposal(
        verifier,
        request_id="recovery-between-compromises",
        digest="recovery-genesis",
        recovery_authorized=True,
    )
    assert verifier.apply(recovery) == "RECOVERED_NEW_LINEAGE"
    assert verifier.apply(
        _proposal(verifier, request_id="recovery-lineage-successor", digest="recovery-successor")
    ) == "COMMITTED"

    verifier.mark_authority_compromised()
    head = (verifier.lineage, verifier.version, verifier.digest)
    history = dict(verifier.history)
    requests = dict(verifier.requests)

    # An ordinary commit from before the first recovery is globally replay-bound,
    # but cannot restore trust after a later independent compromise.
    assert verifier.apply(ordinary) == "NO_OP"
    assert verifier.state is State.RECOVERY_REQUIRED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests

    altered = Proposal(**{**ordinary.__dict__, "digest": "substituted-pre-compromise-policy"})
    try:
        verifier.apply(altered)
    except TransitionError as exc:
        assert exc.code == "REPLAY_CONTENT_MISMATCH"
    else:
        raise AssertionError("altered pre-recovery commit replay was accepted")

    assert verifier.state is State.QUARANTINED
    assert (verifier.lineage, verifier.version, verifier.digest) == head
    assert verifier.history == history
    assert verifier.requests == requests
