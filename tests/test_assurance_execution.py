import json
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


class Controller:
    def __init__(self, report=None, fail=False):
        self.report = report or {"status": "BLOCKED", "queue_resolved": False}
        self.fail = fail
        self.calls = []
    def evaluate(self, node, *, now, resolve):
        self.calls.append((node, now, resolve))
        if self.fail:
            raise RuntimeError("transient")
        return self.report


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.scheduler = AssuranceScheduler(self.tmp.name + "/jobs.db")
        self.life = Life()

    def tearDown(self):
        self.scheduler.close()
        self.tmp.cleanup()

    def test_enqueue_and_blocked_assessment_is_recorded(self):
        controller = Controller()
        service = AssuranceExecutionService(self.scheduler, self.life, controller)
        first = service.enqueue_pending(due=10)
        self.assertEqual(first, ["alpha:3:2:10"])
        self.assertEqual(service.enqueue_pending(due=10), first)
        result = service.run_once(now=10)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["report"]["status"], "BLOCKED")
        self.assertFalse(result["scientific_validation"])
        self.assertIsNotNone(self.scheduler.get(first[0]))

    def test_later_recheck_has_distinct_idempotency_key(self):
        service = AssuranceExecutionService(self.scheduler, self.life, Controller())
        self.assertNotEqual(service.enqueue_pending(due=10),
                            service.enqueue_pending(due=20))

    def test_transient_error_releases_job_for_retry(self):
        service = AssuranceExecutionService(self.scheduler, self.life,
                                            Controller(fail=True))
        key = service.enqueue_pending(due=0)[0]
        result = service.run_once(now=0, retry_delay=7)
        self.assertEqual(result["status"], "RETRY_SCHEDULED")
        self.assertEqual(self.scheduler.get(key)["state"], "pending")
        self.assertEqual(service.run_once(now=6)["status"], "IDLE")
        self.assertEqual(service.run_once(now=7)["status"], "RETRY_SCHEDULED")
