"""Scheduled assurance execution with fail-closed scientific discovery acceptance."""
import json
from .discovery_quality_gate import evaluate_discovery


class AssuranceExecutionService:
    def __init__(self, scheduler, lifecycle, controller, *, dossier_provider=None,
                 authority_verifier=None, discovery_policy=None):
        self.scheduler = scheduler
        self.lifecycle = lifecycle
        self.controller = controller
        self.dossier_provider = dossier_provider
        self.authority_verifier = authority_verifier
        self.discovery_policy = discovery_policy

    def enqueue_pending(self, *, due):
        snapshot = self.lifecycle.registry.snapshot()
        enqueued = []
        for item in self.lifecycle.queue():
            node = item["node"]
            if node not in snapshot:
                continue
            version = snapshot[node]["version"]
            revision, _ = self.lifecycle._latest(node, version)
            key = f"{node}:{version}:{revision}:{due}"
            self.scheduler.enqueue(key, node, due)
            enqueued.append(key)
        return enqueued

    def _assess_discovery(self, node, metadata_report, *, now):
        base = {"scientific_acceptance": "INCONCLUSIVE",
                "scientific_validation": False, "queue_resolved": False}
        if metadata_report.get("status") == "BLOCKED":
            return {**base, "reason": "metadata_assurance_blocked"}
        if self.dossier_provider is None:
            return {**base, "reason": "discovery_dossier_provider_missing"}
        if self.authority_verifier is None:
            return {**base, "reason": "trusted_authority_verifier_missing"}
        dossier = self.dossier_provider(node, metadata_report)
        if not isinstance(dossier, dict):
            return {**base, "reason": "discovery_dossier_invalid"}
        gate = evaluate_discovery(dossier, policy=self.discovery_policy,
                                  authority_verifier=self.authority_verifier)
        result = gate.to_dict()
        result.update(scientific_validation=False, queue_resolved=False,
                      scientific_acceptance=gate.status)
        if gate.status != "SUPPORTED":
            return result
        # Recheck metadata at the commit boundary; never clear queue on a stale pass.
        resolution = self.controller.evaluate(node, now=now, resolve=True)
        result["resolution_report"] = resolution
        result["queue_resolved"] = resolution.get("queue_resolved") is True
        result["scientific_validation"] = result["queue_resolved"]
        if not result["queue_resolved"]:
            result.update(status="INCONCLUSIVE",
                          scientific_acceptance="INCONCLUSIVE",
                          reason="metadata_resolution_not_confirmed")
        else:
            result.update(status="SUPPORTED", scientific_acceptance="SUPPORTED")
        return result

    def run_once(self, *, now, lease_seconds=60, retry_delay=30):
        job = self.scheduler.claim(now, lease_seconds=lease_seconds)
        if job is None:
            return {"status": "IDLE", "processed": False}
        try:
            metadata = self.controller.evaluate(job["node"], now=now, resolve=False)
            discovery = self._assess_discovery(job["node"], metadata, now=now)
            combined = {"status": metadata.get("status", "INCONCLUSIVE"),
                        "metadata_assurance": metadata,
                        "discovery_assurance": discovery,
                        "operational_job_completed": True}
            encoded = json.dumps(combined, sort_keys=True, allow_nan=False)
            acknowledged = self.scheduler.finish(job["job_key"], job["token"], now, encoded)
            return {"status": "COMPLETED" if acknowledged else "LEASE_LOST",
                    "processed": acknowledged, "report": combined,
                    "scientific_acceptance": discovery["scientific_acceptance"],
                    "scientific_validation": discovery["scientific_validation"],
                    "queue_resolved": discovery["queue_resolved"]}
        except Exception as exc:
            released = self.scheduler.retry(job["job_key"], job["token"],
                                            now, now + retry_delay)
            return {"status": "RETRY_SCHEDULED" if released else "LEASE_LOST",
                    "processed": False, "error": type(exc).__name__,
                    "retry_at": now + retry_delay if released else None,
                    "scientific_acceptance": "INCONCLUSIVE",
                    "scientific_validation": False, "queue_resolved": False}
