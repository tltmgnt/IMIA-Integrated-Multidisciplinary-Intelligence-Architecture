"""Connect persistent assurance jobs to the unified assurance controller.

This is a callable local worker, not a daemon or authenticated governance service.
"""
import json


class AssuranceExecutionService:
    def __init__(self, scheduler, lifecycle, controller):
        self.scheduler = scheduler
        self.lifecycle = lifecycle
        self.controller = controller

    def enqueue_pending(self, *, due):
        """Persist one idempotent job per queued node/version/evidence revision."""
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

    def run_once(self, *, now, lease_seconds=60, retry_delay=30):
        """Claim and evaluate one job; blocked claims remain in lifecycle queue."""
        job = self.scheduler.claim(now, lease_seconds=lease_seconds)
        if job is None:
            return {"status": "IDLE", "processed": False}
        try:
            report = self.controller.evaluate(job["node"], now=now, resolve=True)
            # A blocked assessment is a completed attempt, not a successful claim.
            # Its lifecycle queue entry remains for a later, new version/revision job.
            encoded = json.dumps(report, sort_keys=True, allow_nan=False)
            acknowledged = self.scheduler.finish(job["job_key"], job["token"],
                                                  now, encoded)
            return {"status": "COMPLETED" if acknowledged else "LEASE_LOST",
                    "processed": acknowledged, "report": report,
                    "governance_decision": "METADATA_GATE_ONLY",
                    "authenticated_authority": False,
                    "scientific_validation": False}
        except Exception as exc:
            released = self.scheduler.retry(job["job_key"], job["token"],
                                             now, now + retry_delay)
            return {"status": "RETRY_SCHEDULED" if released else "LEASE_LOST",
                    "processed": False, "error": type(exc).__name__,
                    "retry_at": now + retry_delay if released else None,
                    "authenticated_authority": False,
                    "scientific_validation": False}
