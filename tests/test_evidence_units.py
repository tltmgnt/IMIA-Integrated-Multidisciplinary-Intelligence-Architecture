import pytest
from imia.evidence import EvidenceRecord
from imia.units import Quantity, require_compatible

def test_evidence_requires_provenance_fields():
    record = EvidenceRecord(
        evidence_id="E1", source_id="doi:10.example/test", locator="Table 2",
        evidence_type="dataset", collected_at="2026-01-01T00:00:00Z",
        method="manual extraction",
    )
    assert record.validate() == []
    assert len(record.digest()) == 64

def test_evidence_rejects_invalid_timestamp():
    record = EvidenceRecord("E1", "src", "p.2", "paper", "yesterday", "review")
    assert "collected_at must be an ISO-8601 timestamp" in record.validate()

def test_unit_conversion():
    assert Quantity(1, "km").to("m").value == pytest.approx(1000)

def test_incompatible_dimensions_rejected():
    with pytest.raises(ValueError):
        Quantity(1, "m").to("s")
    with pytest.raises(ValueError):
        require_compatible(Quantity(1, "kg"), Quantity(2, "m"))

def test_compatible_force_units():
    require_compatible(Quantity(1, "N"), Quantity(2, "N"))
