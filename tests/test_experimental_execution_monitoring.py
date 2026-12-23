import unittest
from datetime import datetime, timezone
from imia.experimental_execution_monitoring import ExperimentalExecutionMonitor, ExecutionMonitoringError


def plan():
    return {"schema": "imia.autonomous-experimental-design/1.0", "report_id": "m37-001",
        "execution": {"state": "PROPOSED_NOT_EXECUTED"},
        "selection": {"selected_design_id": "d1"},
        "candidate_designs": [{"design_id": "d1", "eligible": True, "design": {"arms": []}}]}


def auth(status="APPROVED"):
    return {"authorization_id": "auth-1", "authorized_by": "review-board",
        "scope": "Execute approved protocol v1", "approved_at": "2026-12-20T10:00:00Z",
        "status": status, "ethics_review_status": "APPROVED"}


def event(kind, eid, when, payload=None, **extra):
    return {"event_type": kind, "event_id": eid, "recorded_by": "operator-1",
            "occurred_at": when, "payload": payload or {}, **extra}


def start():
    return event("EXECUTION_STARTED", "e-start", "2026-12-21T10:00:00Z",
        {"site": "site-a", "protocol_version": "v1"})


def observation():
    return event("OBSERVATION_RECORDED", "e-obs", "2026-12-21T11:00:00Z",
        {"channel": "sensor-a"}, origin="ACTUAL", measurement_id="temperature",
        value=22.4, unit="degC", source_artifact_sha256="a" * 64,
        source_artifact_ref="dataset://run-001")


class ExecutionMonitoringTests(unittest.TestCase):
    def setUp(self):
        self.engine = ExperimentalExecutionMonitor()
        self.now = datetime(2026, 12, 22, tzinfo=timezone.utc)

    def run_monitor(self, events=None, authorization=None, protocol=None):
        return self.engine.monitor(campaign_id="c1", m37_plan=protocol or plan(),
            authorization=authorization or auth(), events=events or [start(), observation()], now=self.now)

    def test_report_schema_and_in_progress_state(self):
        r = self.run_monitor()
        self.assertEqual(r["schema"], "imia.experimental-execution-monitoring/1.0")
        self.assertEqual(r["execution"]["state"], "IN_PROGRESS")

    def test_binds_m37_report_and_selected_design(self):
        r = self.run_monitor()
        self.assertEqual(r["upstream"]["m37_plan_report_id"], "m37-001")
        self.assertEqual(r["upstream"]["selected_design_id"], "d1")
        self.assertEqual(len(r["upstream"]["m37_plan_digest"]), 64)

    def test_requires_approved_authorization(self):
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(authorization=auth("PENDING"))

    def test_requires_ethics_review(self):
        a = auth()
        a["ethics_review_status"] = "PENDING"
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(authorization=a)

    def test_requires_selected_design(self):
        p = plan()
        p["selection"]["selected_design_id"] = None
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(protocol=p)

    def test_requires_eligible_selected_design(self):
        p = plan()
        p["candidate_designs"][0]["eligible"] = False
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(protocol=p)

    def test_rejects_non_m37_schema(self):
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(protocol={})

    def test_requires_execution_start(self):
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[observation()])

    def test_requires_exactly_one_start(self):
        s = start()
        s2 = event("EXECUTION_STARTED", "e-start-2", "2026-12-21T10:01:00Z",
                   {"site": "site-a", "protocol_version": "v1"})
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[s, s2, observation()])

    def test_rejects_simulated_observation(self):
        o = observation()
        o["origin"] = "SIMULATED"
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[start(), o])

    def test_requires_source_sha256(self):
        o = observation()
        o["source_artifact_sha256"] = "bad"
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[start(), o])

    def test_requires_actual_origin_attestation(self):
        o = observation()
        del o["origin"]
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[start(), o])

    def test_rejects_naive_timestamp(self):
        o = observation()
        o["occurred_at"] = "2026-12-21T11:00:00"
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[start(), o])

    def test_requires_unique_event_ids(self):
        o = observation()
        o["event_id"] = "e-start"
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[start(), o])

    def test_protocol_deviation_is_preserved(self):
        d = event("PROTOCOL_DEVIATION", "e-dev", "2026-12-21T10:30:00Z",
            {"deviation_id": "dev-1", "description": "Missed scheduled reading"})
        r = self.run_monitor(events=[start(), d, observation()])
        self.assertEqual(r["execution"]["deviation_count"], 1)
        self.assertEqual(r["protocol_deviations"][0]["resolution_status"], "OPEN")

    def test_instrument_calibration_is_preserved(self):
        c = event("INSTRUMENT_CALIBRATED", "e-cal", "2026-12-21T09:00:00Z",
            {"instrument_id": "sensor-a", "certificate_ref": "cert://123",
             "calibrated_at": "2026-12-20T09:00:00Z", "valid_until": "2027-01-20T09:00:00Z"})
        r = self.run_monitor(events=[c, start(), observation()])
        self.assertEqual(r["instrument_calibrations"][0]["instrument_id"], "sensor-a")

    def test_completion_requires_observation_and_is_last(self):
        done = event("EXECUTION_COMPLETED", "e-done", "2026-12-21T12:00:00Z",
            {"completion_note": "Protocol session closed"})
        r = self.run_monitor(events=[start(), observation(), done])
        self.assertTrue(r["execution"]["completed"])
        self.assertEqual(r["execution"]["state"], "COMPLETED_PENDING_REVIEW")
        with self.assertRaises(ExecutionMonitoringError):
            self.run_monitor(events=[start(), done])

    def test_no_evidence_is_auto_accepted(self):
        r = self.run_monitor()
        self.assertFalse(r["evidence_governance"]["source_artifacts_verified"])
        self.assertFalse(r["evidence_governance"]["scientific_findings_accepted"])
        self.assertFalse(r["evidence_governance"]["causal_claim_accepted"])

    def test_append_only_ledger(self):
        self.run_monitor()
        self.run_monitor()
        self.assertTrue(self.engine.verify_ledger()["valid"])
        self.assertEqual(self.engine.verify_ledger()["records"], 2)

    def test_ledger_blocks_mutation(self):
        self.run_monitor()
        with self.assertRaises(Exception):
            self.engine.db.execute("UPDATE execution_monitoring_reports SET report_json='{}'")
        self.engine.db.rollback()
        with self.assertRaises(Exception):
            self.engine.db.execute("DELETE FROM execution_monitoring_reports")
        self.engine.db.rollback()


if __name__ == "__main__":
    unittest.main()
