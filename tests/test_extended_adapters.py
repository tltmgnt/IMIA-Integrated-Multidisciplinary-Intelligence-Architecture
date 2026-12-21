"""Extended domain adapter contract and metadata tests."""
import pytest
from imia.adapters import ADAPTERS, validate_domain
from imia.contracts import Node, ScientificSystem

CASES = [
    [
        "neuroscience",
        "neuron",
        [
            "species",
            "measurement_method",
            "spatial_scale"
        ]
    ],
    [
        "medicine",
        "clinical_observation",
        [
            "population",
            "study_design",
            "evidence_reference"
        ]
    ],
    [
        "astronomy",
        "celestial_object",
        [
            "reference_frame",
            "observation_time",
            "instrument"
        ]
    ],
    [
        "earth and environmental sciences",
        "ecosystem",
        [
            "location",
            "time_scale",
            "measurement_method"
        ]
    ],
    [
        "economics",
        "economic_model",
        [
            "population",
            "time_period",
            "assumptions"
        ]
    ],
    [
        "cognitive science",
        "cognitive_model",
        [
            "task_protocol",
            "population",
            "measurement_method"
        ]
    ],
    [
        "materials science",
        "material",
        [
            "composition",
            "measurement_conditions",
            "measurement_method"
        ]
    ],
    [
        "information science",
        "information_object",
        [
            "schema",
            "provenance",
            "version"
        ]
    ]
]

@pytest.mark.parametrize("domain,kind,keys", CASES)
def test_extended_domain(domain, kind, keys):
    system = ScientificSystem("S-1", "Domain test", domain,
        nodes=[Node("n1", "Example", kind)])
    result = validate_domain(system)
    assert result.valid
    assert all(any(key in w for w in result.warnings) for key in keys)
    assert f"{domain}_metadata" in result.checks_performed
    system.nodes[0].attributes.update({key: "documented" for key in keys})
    assert not validate_domain(system).warnings
    assert not ADAPTERS[domain].validate(ScientificSystem("S-2", "Mismatch", "physics")).valid

def test_unknown_domain_still_unsupported():
    assert not validate_domain(ScientificSystem("S", "Unknown", "unknown")).valid
