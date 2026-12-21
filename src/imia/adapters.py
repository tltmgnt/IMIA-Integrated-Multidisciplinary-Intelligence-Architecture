"""Initial domain adapters for IMIA's shared scientific-system contract.

These adapters perform lightweight schema/metadata checks only. They are not
scientific solvers, proof checkers, chemical validators, or safety assessors.
"""
from dataclasses import dataclass, field
from typing import Any

from imia.contracts import ScientificSystem


@dataclass
class AdapterResult:
    domain: str
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checks_performed: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "checks_performed": self.checks_performed,
        }


class DomainAdapter:
    """Base adapter: validates the shared contract and declared domain."""

    domain = "unspecified"

    def validate(self, system: ScientificSystem) -> AdapterResult:
        errors = system.validate()
        warnings: list[str] = []
        checks = ["shared_contract"]
        if system.domain.lower() != self.domain:
            errors.append(
                f"adapter domain mismatch: expected {self.domain}, got {system.domain}"
            )
        self.validate_nodes(system, errors, warnings, checks)
        return AdapterResult(self.domain, not errors, errors, warnings, checks)

    def validate_nodes(
        self,
        system: ScientificSystem,
        errors: list[str],
        warnings: list[str],
        checks: list[str],
    ) -> None:
        """Override for domain-specific metadata checks."""


class MathematicsAdapter(DomainAdapter):
    domain = "mathematics"

    def validate_nodes(self, system, errors, warnings, checks):
        checks.append("mathematical_representation_metadata")
        for node in system.nodes:
            if node.kind in {"theorem", "conjecture", "proof", "definition"}:
                if not node.attributes.get("statement"):
                    warnings.append(f"{node.id}: mathematical statement metadata absent")
            if node.kind == "proof" and not node.attributes.get("proof_system"):
                warnings.append(f"{node.id}: proof_system not specified")


class PhysicsAdapter(DomainAdapter):
    domain = "physics"

    def validate_nodes(self, system, errors, warnings, checks):
        checks.append("physical_quantity_metadata")
        for node in system.nodes:
            if node.kind in {"quantity", "observable", "parameter"}:
                if not node.attributes.get("unit"):
                    warnings.append(f"{node.id}: unit not specified")
            if node.kind == "model" and not node.attributes.get("regime"):
                warnings.append(f"{node.id}: model regime not specified")


class ChemistryAdapter(DomainAdapter):
    domain = "chemistry"

    def validate_nodes(self, system, errors, warnings, checks):
        checks.append("chemical_entity_metadata")
        for node in system.nodes:
            if node.kind in {"species", "compound", "element"}:
                if not node.attributes.get("chemical_identifier"):
                    warnings.append(
                        f"{node.id}: chemical_identifier (e.g. curated registry ID) absent"
                    )
            if node.kind == "reaction" and not node.attributes.get("balanced"):
                warnings.append(f"{node.id}: reaction balance not recorded")


class BiologyAdapter(DomainAdapter):
    domain = "biology"

    def validate_nodes(self, system, errors, warnings, checks):
        checks.append("biological_context_metadata")
        for node in system.nodes:
            if node.kind in {"organism", "tissue", "cell", "sample"}:
                if not node.attributes.get("taxon_or_context"):
                    warnings.append(f"{node.id}: taxon_or_context not specified")
            if node.kind in {"gene", "protein", "metabolite"}:
                if not node.attributes.get("identifier"):
                    warnings.append(f"{node.id}: stable biological identifier absent")


class EngineeringAdapter(DomainAdapter):
    domain = "engineering"

    def validate_nodes(self, system, errors, warnings, checks):
        checks.append("engineering_design_metadata")
        for node in system.nodes:
            if node.kind in {"component", "subsystem", "interface"}:
                if not node.attributes.get("specification"):
                    warnings.append(f"{node.id}: specification not recorded")
            if node.kind in {"component", "subsystem"}:
                if not node.attributes.get("verification_method"):
                    warnings.append(f"{node.id}: verification_method not recorded")




class MetadataDomainAdapter(DomainAdapter):
    """Lightweight checks of declared metadata, not scientific validation."""

    kinds: tuple[str, ...] = ()
    required_metadata: tuple[str, ...] = ()

    def validate_nodes(self, system, errors, warnings, checks):
        checks.append(f"{self.domain}_metadata")
        for node in system.nodes:
            if node.kind in self.kinds:
                for key in self.required_metadata:
                    if key not in node.attributes or node.attributes[key] is None or node.attributes[key] == "":
                        warnings.append(f"{node.id}: {key} not recorded")

class NeuroscienceAdapter(MetadataDomainAdapter):
    domain = "neuroscience"
    kinds = ["neuron","brain_region","neural_signal"]
    required_metadata = ["species","measurement_method","spatial_scale"]

class MedicineAdapter(MetadataDomainAdapter):
    domain = "medicine"
    kinds = ["clinical_observation","clinical_model","patient_cohort"]
    required_metadata = ["population","study_design","evidence_reference"]

class AstronomyAdapter(MetadataDomainAdapter):
    domain = "astronomy"
    kinds = ["celestial_object","observation","orbit"]
    required_metadata = ["reference_frame","observation_time","instrument"]

class EarthEnvironmentalAdapter(MetadataDomainAdapter):
    domain = "earth and environmental sciences"
    kinds = ["ecosystem","environmental_observation","climate_model"]
    required_metadata = ["location","time_scale","measurement_method"]

class EconomicsAdapter(MetadataDomainAdapter):
    domain = "economics"
    kinds = ["economic_model","market","economic_indicator"]
    required_metadata = ["population","time_period","assumptions"]

class CognitiveScienceAdapter(MetadataDomainAdapter):
    domain = "cognitive science"
    kinds = ["cognitive_model","task","behavioral_observation"]
    required_metadata = ["task_protocol","population","measurement_method"]

class MaterialsScienceAdapter(MetadataDomainAdapter):
    domain = "materials science"
    kinds = ["material","material_property","specimen"]
    required_metadata = ["composition","measurement_conditions","measurement_method"]

class InformationScienceAdapter(MetadataDomainAdapter):
    domain = "information science"
    kinds = ["information_object","dataset","information_model"]
    required_metadata = ["schema","provenance","version"]


ADAPTERS: dict[str, DomainAdapter] = {
    adapter.domain: adapter
    for adapter in (
        MathematicsAdapter(),
        PhysicsAdapter(),
        ChemistryAdapter(),
        BiologyAdapter(),
        EngineeringAdapter(),
        NeuroscienceAdapter(),
        MedicineAdapter(),
        AstronomyAdapter(),
        EarthEnvironmentalAdapter(),
        EconomicsAdapter(),
        CognitiveScienceAdapter(),
        MaterialsScienceAdapter(),
        InformationScienceAdapter(),
    )
}


def validate_domain(system: ScientificSystem) -> AdapterResult:
    """Validate with the adapter selected by the system's declared domain."""
    adapter = ADAPTERS.get(system.domain.lower())
    if adapter is None:
        return AdapterResult(
            domain=system.domain,
            valid=False,
            errors=[f"no domain adapter registered for: {system.domain}"],
            warnings=[],
            checks_performed=[],
        )
    return adapter.validate(system)
