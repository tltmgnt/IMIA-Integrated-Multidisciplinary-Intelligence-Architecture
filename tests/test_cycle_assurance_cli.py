import json

import pytest

from imia.campaign_evidence_registry import CampaignEvidenceRegistry
from imia.cycle_assurance import assess_cycle, _read_object


def test_assess_cycle_blocks_empty_registry_without_fabricating_records():
    result = assess_cycle(
        CampaignEvidenceRegistry().to_dict(),
        cycle_id="m60-test-cycle",
        formal_checks={},
        adversarial_reviews={},
        independent_reviews={},
        require_authenticated_reviews=False,
    )
    assert result["status"] == "BLOCKED"
    assert result["cycle_complete"] is False
    assert result["campaigns_found"] == 0
    assert result["campaigns_expected"] == 6
    assert len(result["errors"]) >= 6
    assert result["solution_claim"] is False
    assert result["theorem_verified"] is False
    assert result["cross_campaign_synthesis_ready"] is False


def test_assess_cycle_requires_mapping_inputs():
    with pytest.raises(TypeError, match="formal_checks"):
        assess_cycle(
            CampaignEvidenceRegistry().to_dict(),
            cycle_id="m60-test-cycle",
            formal_checks=[],  # type: ignore[arg-type]
            adversarial_reviews={},
            independent_reviews={},
            require_authenticated_reviews=False,
        )


def test_read_object_rejects_non_object_json(tmp_path):
    source = tmp_path / "array.json"
    source.write_text(json.dumps([]), encoding="utf-8")
    with pytest.raises(TypeError, match="expected a JSON object"):
        _read_object(source)


def test_assess_cycle_rejects_tampered_registry_digest():
    registry = CampaignEvidenceRegistry().to_dict()
    registry["schema"] = "unexpected"
    with pytest.raises(ValueError, match="unsupported campaign evidence registry schema"):
        assess_cycle(
            registry,
            cycle_id="m60-test-cycle",
            formal_checks={},
            adversarial_reviews={},
            independent_reviews={},
        )
