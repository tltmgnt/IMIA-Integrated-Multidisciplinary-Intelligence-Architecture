"""Synchronous assurance monitoring and recovery orchestration.

Local prototype: callers must use this boundary; it does not authenticate users.
"""
from .assurance_controller import AssuranceController


class RecoveryWorker:
    def __init__(self, lifecycle, max_states=100000):
        self.life = lifecycle
        self.controller = AssuranceController(lifecycle, max_states=max_states)

    def sweep(self, *, now):
        """Evaluate current evidence for all heads, invalidating failures."""
        nodes = sorted(self.life.registry.snapshot())
        return [self.life.evaluate(node, now=now) for node in nodes]

    def run(self, *, now):
        """Sweep for expired evidence, then attempt queued claims in dependency order."""
        sweep = self.sweep(now=now)
        attempts = self.controller.process_queue(now=now)
        return {"sweep": sweep, "attempts": attempts,
                "scientific_validation": False, "authenticated_authority": False}

    def recover(self, node, artifact, dependencies, manifest, *, now):
        """Register a new version and evidence; review is still a separate step.

        Does not approve a claim or clear its queue. A failure after put may leave
        a pending version; this is fail-closed, not an atomic multi-step operation.
        """
        result = self.life.registry.put(node, artifact, dependencies)
        revision = self.life.register(node, manifest)
        return {"version": result["version"], "revision": revision,
                "invalidated": result["invalidated"], "status": "PENDING_REVIEW"}
