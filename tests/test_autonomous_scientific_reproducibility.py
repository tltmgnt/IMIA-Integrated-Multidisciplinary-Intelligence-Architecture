import unittest

from imia.autonomous_scientific_reproducibility import (
    ExperimentRecord, Measurement, ReplicationOutcome, ReplicationProtocol,
    ReproducibilityRegistry,
)


def record(identifier="source", *, lab="lab-a", operator="op-a", instrument="inst-a",
           value=10.0, uncertainty=0.5, unit="m", schema="scalar-v1",
           protocol="sha256:protocol"):
    return ExperimentRecord(
        experiment_id=identifier, protocol_digest=protocol, outcome_schema=schema,
        laboratory_id=lab, operator_id=operator, instrument_id=instrument,
        measurement=Measurement(value, unit, uncertainty, "cal:" + identifier, "data:" + identifier),
        preregistered_at="2026-01-01T00:00:00Z", observed_at="2026-01-02T00:00:00Z",
        provenance_ref="provenance:" + identifier,
    )


def setup_registry(threshold=2.0):
    registry = ReproducibilityRegistry()
    registry.register_source(record())
    registry.preregister_replication(ReplicationProtocol(
        "protocol-1", "source", "sha256:protocol", threshold, "2026-01-03T00:00:00Z"))
    return registry


class ReproducibilityTests(unittest.TestCase):
    def test_source_registration_and_audit(self):
        r = setup_registry()
        self.assertTrue(r.verify_audit_chain())
        self.assertEqual(len(r.audit_events()), 2)

    def test_consistent_independent_replication(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b", value=10.8))
        self.assertEqual(result.outcome, ReplicationOutcome.CONSISTENT)

    def test_divergent_replication(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b", value=20))
        self.assertEqual(result.outcome, ReplicationOutcome.DIVERGENT)

    def test_different_lab_required(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", operator="op-b", instrument="inst-b"))
        self.assertEqual(result.outcome, ReplicationOutcome.INDETERMINATE)

    def test_different_operator_required(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", instrument="inst-b"))
        self.assertEqual(result.outcome, ReplicationOutcome.INDETERMINATE)

    def test_different_instrument_required(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b"))
        self.assertEqual(result.outcome, ReplicationOutcome.INDETERMINATE)

    def test_unit_mismatch_not_comparable(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b", unit="cm"))
        self.assertEqual(result.outcome, ReplicationOutcome.NOT_COMPARABLE)

    def test_schema_mismatch_not_comparable(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b", schema="vector-v1"))
        self.assertEqual(result.outcome, ReplicationOutcome.NOT_COMPARABLE)

    def test_protocol_digest_must_match(self):
        r = setup_registry()
        with self.assertRaises(ValueError):
            r.register_replication("protocol-1", "rep-1", record(
                "rep-1", lab="lab-b", operator="op-b", instrument="inst-b", protocol="changed"))

    def test_preregistration_digest_must_match_source(self):
        r = ReproducibilityRegistry()
        r.register_source(record())
        with self.assertRaises(ValueError):
            r.preregister_replication(ReplicationProtocol(
                "p", "source", "other", 2, "2026-01-03T00:00:00Z"))

    def test_unknown_source_rejected(self):
        with self.assertRaises(KeyError):
            ReproducibilityRegistry().preregister_replication(ReplicationProtocol(
                "p", "missing", "x", 2, "time"))

    def test_duplicate_source_rejected(self):
        r = ReproducibilityRegistry()
        r.register_source(record())
        with self.assertRaises(ValueError):
            r.register_source(record())

    def test_duplicate_replication_rejected(self):
        r = setup_registry()
        item = record("rep-1", lab="lab-b", operator="op-b", instrument="inst-b")
        r.register_replication("protocol-1", "rep-1", item)
        with self.assertRaises(ValueError):
            r.register_replication("protocol-1", "rep-1", item)

    def test_nonfinite_measurement_rejected(self):
        with self.assertRaises(ValueError):
            Measurement(float("nan"), "m", 0.1, "cal", "data")

    def test_negative_uncertainty_rejected(self):
        with self.assertRaises(ValueError):
            Measurement(1, "m", -0.1, "cal", "data")

    def test_missing_calibration_reference_rejected(self):
        with self.assertRaises(ValueError):
            Measurement(1, "m", 0.1, "", "data")

    def test_zero_uncertainty_exact_match(self):
        r = ReproducibilityRegistry()
        r.register_source(record(uncertainty=0))
        r.preregister_replication(ReplicationProtocol(
            "p", "source", "sha256:protocol", 0, "time"))
        result = r.register_replication("p", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b",
            uncertainty=0, value=10))
        self.assertEqual(result.normalized_difference, 0)
        self.assertEqual(result.outcome, ReplicationOutcome.CONSISTENT)

    def test_zero_uncertainty_mismatch_diverges(self):
        r = ReproducibilityRegistry()
        r.register_source(record(uncertainty=0))
        r.preregister_replication(ReplicationProtocol(
            "p", "source", "sha256:protocol", 0, "time"))
        result = r.register_replication("p", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b",
            uncertainty=0, value=11))
        self.assertEqual(result.outcome, ReplicationOutcome.DIVERGENT)

    def test_assessment_preserves_limitations(self):
        r = setup_registry()
        result = r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b"))
        self.assertTrue(any("not independently authenticated" in x for x in result.limitations))

    def test_no_automatic_claim_promotion(self):
        r = setup_registry()
        r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b"))
        self.assertFalse(any("CLAIM_PROMOTED" in str(e) for e in r.audit_events()))

    def test_audit_chain_after_replication(self):
        r = setup_registry()
        r.register_replication("protocol-1", "rep-1", record(
            "rep-1", lab="lab-b", operator="op-b", instrument="inst-b"))
        self.assertTrue(r.verify_audit_chain())


if __name__ == "__main__":
    unittest.main()
