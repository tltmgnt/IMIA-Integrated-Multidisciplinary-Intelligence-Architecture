"""M57: conservative in-memory claim lifecycle over reviewed candidates.

Caller supplies trusted review decisions and a complete revocation set. This
module does not authenticate evidence or persist decisions.
"""
from dataclasses import dataclass
from m56_reproduction_review import review_reproduction
from m55_attestation import manifest_id


@dataclass(frozen=True)
class Claim:
    id: str
    manifest: str
    dependencies: tuple = ()


@dataclass(frozen=True)
class Decision:
    claim: str
    version: int
    status: str
    reason: str


class Registry:
    def __init__(self):
        self._claims = {}
        self._history = {}
        self._evidence = {}
        self._revoked = set()

    def register(self, claim):
        if not isinstance(claim, Claim) or not claim.id or not claim.manifest:
            raise ValueError("invalid claim")
        if claim.id in self._claims:
            raise ValueError("claim already exists")
        if not isinstance(claim.dependencies, tuple) or any(
                d not in self._claims for d in claim.dependencies):
            raise ValueError("dependencies must already be registered")
        self._claims[claim.id] = claim
        self._history[claim.id] = []
        self._record(claim.id, "PROPOSED", "registered")

    def _record(self, cid, status, reason):
        history = self._history[cid]
        history.append(Decision(cid, len(history)+1, status, reason))

    def history(self, cid):
        return tuple(self._history[cid])

    def status(self, cid):
        return self._history[cid][-1].status

    def submit(self, cid, manifest, runs, review):
        claim = self._claims[cid]
        if manifest_id(manifest) != claim.manifest:
            raise ValueError("manifest mismatch")
        # Snapshot caller-owned data before storing it for later reevaluation.
        from copy import deepcopy
        evidence = deepcopy((manifest, runs, review))
        self._evidence[cid] = evidence
        self._refresh()

    def revoke(self, identifier):
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("invalid revocation identifier")
        self._revoked.add(identifier)
        self._refresh()

    def _refresh(self):
        # Registration order is topological: dependencies must preexist.
        for cid, claim in self._claims.items():
            if claim.manifest in self._revoked:
                status, reason = "REVOKED", "manifest revoked"
            elif cid not in self._evidence:
                status, reason = "PROPOSED", "no evidence"
            else:
                manifest, runs, review = self._evidence[cid]
                result = review_reproduction(manifest, runs, review, self._revoked)
                if result == "REVOKED":
                    status, reason = "REVOKED", "supporting evidence revoked"
                elif result != "REVIEWED_CANDIDATE":
                    status, reason = "UNDER_REVIEW", result
                elif any(self.status(d) != "REVIEWED_CANDIDATE"
                         for d in claim.dependencies):
                    status, reason = "BLOCKED", "dependency not reviewed"
                else:
                    status, reason = "REVIEWED_CANDIDATE", "review gate passed"
            last = self._history[cid][-1]
            if (last.status, last.reason) != (status, reason):
                self._record(cid, status, reason)
