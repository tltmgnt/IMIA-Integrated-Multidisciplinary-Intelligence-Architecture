"""Unified local assurance gate. Metadata authorization is not authentication."""
from .dependency_gate import assess
from .evidence_registry import assess_evidence
from .isvee import reproduce
from .integration_acceptance import digest


class AssuranceController:
    """Use this API as the acceptance boundary; legacy APIs remain accessible."""
    def __init__(self, lifecycle, max_states=100000):
        if type(max_states) is not int or max_states < 1:
            raise ValueError("positive per-artifact state budget required")
        self.life = lifecycle
        self.registry = lifecycle.registry
        self.db = lifecycle.db
        self.max_states = max_states

    def evaluate(self, node, *, now, resolve=False):
        """Evaluate the entire closure in one transaction; optionally release queue item."""
        if type(resolve) is not bool:
            raise ValueError("resolve must be boolean")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            snapshot = self.registry._snapshot()
            gate = assess(snapshot, node)
            errors = list(gate["errors"])
            checks = {}
            for name in gate["checked_nodes"]:
                entry = snapshot[name]
                if entry["stale"]:
                    errors.append("stale: " + name)
                revision, manifest = self.life._latest(name, entry["version"])
                evidence = assess_evidence(manifest, entry["artifact"], entry["version"],
                    now=now, authorized_reviewers=self.life.reviewers)
                reproduction = reproduce(entry["artifact"], max_states=self.max_states)
                checks[name] = {"version": entry["version"], "revision": revision,
                                "evidence": evidence, "reproduction": reproduction}
                if evidence["status"] != "METADATA_REQUIREMENTS_MET":
                    errors.append("evidence blocked: " + name)
                if reproduction["status"] != "LOCAL_REPRODUCTION_PASS":
                    errors.append("local reproduction blocked: " + name)
            accepted = not errors
            if accepted and resolve:
                self.db.execute("DELETE FROM evidence_queue WHERE node=?", (node,))
            self.registry._event("ASSURANCE_EVALUATED", node,
                {"accepted": accepted, "resolved": accepted and resolve,
                 "evaluated_at": str(now), "errors": errors})
            return {"schema": "imia.unified-assurance/0.1", "target": node,
                    "status": "AUTHORIZED_METADATA_ACCEPTANCE" if accepted else "BLOCKED",
                    "errors": errors, "checks": checks, "queue_resolved": accepted and resolve,
                    "scientific_validation": False, "authenticated_authority": False}

    def schedule(self):
        """Order queued nodes by dependency depth; reject cycles rather than guess."""
        with self.db:
            self.db.execute("BEGIN")
            snapshot = self.registry._snapshot()
            queued = [n for (n,) in self.db.execute("SELECT node FROM evidence_queue")]
            def depth(n, active):
                if n in active:
                    raise ValueError("dependency cycle")
                if n not in snapshot:
                    raise ValueError("missing queued dependency: " + n)
                return 1 + max((depth(d, active | {n}) for d in
                                snapshot[n]["dependencies"]), default=-1)
            return sorted(queued, key=lambda n: (depth(n, set()), n))

    def process_queue(self, *, now):
        """Attempt queued claims in dependency order; blocked items remain queued."""
        return [self.evaluate(n, now=now, resolve=True) for n in self.schedule()]
