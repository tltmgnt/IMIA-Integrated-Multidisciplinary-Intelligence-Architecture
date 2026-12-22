import tempfile
import unittest

from imia.assurance_scheduler import AssuranceScheduler
from imia.assurance_execution import AssuranceExecutionService


class Registry:
    def snapshot(self):
        return {"alpha": {"version": 3}}


class Life:
    registry = Registry()
    def queue(self):
        return [{"node": "alpha"}]
    def _latest(self, node, version):
        return 2, {"expires_at": "unused"}


def valid_dossier():
    return {
        "claim_id": "claim-001",
        "hypothesis": "Intervention A improves outcome B under condition C.",
        "artifact_version": "1.0.0",
        "provenance_complete": True,
        "reproducibility_package": True,
        "preregistered_method": True,
        "uncertainty_quantified": True,
        "counterevidence_reviewed": True,
        "evidence": [{"tier": "primary", "traceable": True}],
        "replications": [
            {"independent": True, "outcome": "reproduced"},
            {"independent": True, "outcome": "reproduced"},
        ],
        "adversarial_tests": [{"outcome": "passed"}],
        "authority_record": {"review_id": "trusted-review"},
    }


class Controller:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []
    def evaluate(self, node, *, now, resolve):
        self.calls.append((node, now, resolve))
        return {
            "status": "AUTHORIZED_METADATA_ACCEPTANCE" if self.accepted else "BLOCKED",
            "queue_resolved": bool(self.accepted and resolve),
        }


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.scheduler = AssuranceScheduler(self.tmp.name + "/jobs.db")
        self.life = Life()

    def tearDown(self):
        self.scheduler.close()
        self.tmp.cleanup()

    def make_service(self, **kwargs):
        service = AssuranceExecutionService(
            self.scheduler, self.life, kwargs.pop("controller", Controller()), **kwargs
        )
        service.enqueue_pending(due=10)
        return service

    def test_supported_gate_then_resolves_queue(self):
        service = self.make_service(
            dossier_provider=lambda node, report: valid_dossier(),
            authority_verifier=lambda record: record.get("review_id") == "trusted-review",
        )
        result = service.run_once(now=10)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["scientific_acceptance"], "SUPPORTED")
        self.assertTrue(result["scientific_validation"])
        self.assertTrue(result["queue_resolved"])

    def test_missing_authority_fails_closed_and_does_not_resolve(self):
        controller = Controller()
        service = self.make_service(
            controller=controller,
            dossier_provider=lambda node, report: valid_dossier(),
        )
        result = service.run_once(now=10)
        self.assertEqual(result["scientific_acceptance"], "INCONCLUSIVE")
        self.assertFalse(result["queue_resolved"])
        self.assertEqual(controller.calls, [("alpha", 10, False)])

    def test_failed_replication_does_not_resolve_queue(self):
        controller = Controller()
        dossier = valid_dossier()
        dossier["replications"] = [{"independent": True, "outcome": "reproduced"}]
        service = self.make_service(
            controller=controller,
            dossier_provider=lambda node, report: dossier,
            authority_verifier=lambda _: True,
        )
        result = service.run_once(now=10)
        self.assertEqual(result["scientific_acceptance"], "INCONCLUSIVE")
        self.assertFalse(result["queue_resolved"])
        self.assertEqual(controller.calls, [("alpha", 10, False)])

    def test_metadata_block_prevents_discovery_acceptance(self):
        service = self.make_service(
            controller=Controller(accepted=False),
            dossier_provider=lambda node, report: valid_dossier(),
            authority_verifier=lambda _: True,
        )
        result = service.run_once(now=10)
        self.assertEqual(result["scientific_acceptance"], "INCONCLUSIVE")
        self.assertFalse(result["scientific_validation"])

    def test_dossier_provider_error_retries_job(self):
        service = self.make_service(
            dossier_provider=lambda node, report: (_ for _ in ()).throw(RuntimeError()),
            authority_verifier=lambda _: True,
        )
        result = service.run_once(now=10, retry_delay=5)
        self.assertEqual(result["status"], "RETRY_SCHEDULED")
        self.assertFalse(result["queue_resolved"])


if __name__ == "__main__":
    unittest.main()
