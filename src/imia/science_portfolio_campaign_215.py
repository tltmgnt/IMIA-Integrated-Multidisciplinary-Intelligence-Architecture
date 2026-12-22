"""IMIA Milestone 215: extensible all-sciences research campaign portfolio.

The catalog is a planning taxonomy, not a claim of exhaustive coverage. Creating a
campaign creates plans and empty evidence slots; it does not run experiments or
establish findings.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
import hashlib
import json
import re
from typing import Iterable

CAMPAIGN_STAGES = (
    "QUESTION_FORMULATION", "STATE_OF_KNOWLEDGE", "SYSTEM_REPRESENTATION",
    "GAP_ANALYSIS", "HYPOTHESIS_GENERATION", "PROTOCOL_PREREGISTRATION",
    "DATA_AND_MATERIALS", "EXPERIMENT_OR_ANALYSIS", "COUNTEREXAMPLE_AND_RED_TEAM",
    "REPRODUCIBILITY", "INDEPENDENT_REVIEW", "SYNTHESIS_AND_PUBLICATION",
)
STAGE_STATES = frozenset({"NOT_STARTED", "PLANNED", "IN_PROGRESS", "BLOCKED",
                          "INCONCLUSIVE", "COMPLETE", "FAILED"})
CLAIM_STATES = frozenset({"PROPOSED", "UNDER_REVIEW", "SUPPORTED", "REPRODUCED",
                          "REJECTED", "INCONCLUSIVE"})
PROOF_VALIDITY = "NOT_VERIFIED"
THEOREM_RESOLUTION = "NOT_ASSESSED"

# Domain catalog is broad and extensible; disciplines are planning tracks, not silos.
SCIENCE_DOMAINS: dict[str, tuple[str, ...]] = {
    "formal_sciences": (
        "mathematics", "statistics", "logic", "theoretical_computer_science",
        "information_theory", "systems_science", "operations_research",
    ),
    "physical_sciences": (
        "physics", "astronomy", "astrophysics", "optics", "acoustics",
        "plasma_physics", "nuclear_physics", "condensed_matter_physics",
    ),
    "chemical_and_material_sciences": (
        "chemistry", "analytical_chemistry", "organic_chemistry",
        "inorganic_chemistry", "physical_chemistry", "biochemistry",
        "materials_science", "nanoscience",
    ),
    "earth_and_space_sciences": (
        "geology", "geophysics", "geochemistry", "meteorology",
        "oceanography", "hydrology", "glaciology", "planetary_science",
        "remote_sensing",
    ),
    "life_sciences": (
        "molecular_biology", "cell_biology", "genetics", "genomics",
        "evolutionary_biology", "ecology", "microbiology", "neuroscience",
        "developmental_biology", "systems_biology", "bioinformatics",
    ),
    "health_and_medicine": (
        "medicine", "clinical_research", "public_health", "epidemiology",
        "pharmacology", "toxicology", "nursing_science", "dentistry",
        "veterinary_medicine", "health_services_research", "nutrition_science",
    ),
    "agricultural_and_food_sciences": (
        "agronomy", "soil_science", "plant_science", "animal_science",
        "forestry", "fisheries_science", "food_science", "agricultural_economics",
        "precision_agriculture",
    ),
    "environmental_and_climate_sciences": (
        "environmental_science", "climate_science", "conservation_science",
        "environmental_chemistry", "sustainability_science", "environmental_health",
        "biogeography", "carbon_cycle_science",
    ),
    "engineering_sciences": (
        "mechanical_engineering", "electrical_engineering", "civil_engineering",
        "chemical_engineering", "aerospace_engineering", "biomedical_engineering",
        "industrial_engineering", "robotics", "control_engineering",
        "manufacturing_science", "energy_systems",
    ),
    "computing_and_information_sciences": (
        "computer_science", "artificial_intelligence", "machine_learning",
        "cybersecurity", "software_engineering", "human_computer_interaction",
        "data_science", "distributed_systems", "computational_science",
    ),
    "social_sciences": (
        "economics", "sociology", "political_science", "anthropology",
        "human_geography", "demography", "communication_science",
        "education_research", "organizational_science", "criminology",
    ),
    "behavioral_and_cognitive_sciences": (
        "psychology", "cognitive_science", "behavioral_economics",
        "linguistics", "decision_science", "learning_sciences",
        "neuropsychology", "human_factors",
    ),
    "interdisciplinary_sciences": (
        "complexity_science", "network_science", "computational_biology",
        "biophysics", "astrobiology", "digital_health", "science_of_science",
        "risk_science", "translational_research",
    ),
}

DOMAIN_DESCRIPTIONS = {
    "formal_sciences": "Mathematical, logical, statistical, and computational foundations.",
    "physical_sciences": "Matter, energy, forces, radiation, and physical systems.",
    "chemical_and_material_sciences": "Composition, transformations, materials, and molecular systems.",
    "earth_and_space_sciences": "Earth systems, oceans, atmosphere, planets, and the wider universe.",
    "life_sciences": "Living systems from molecules and cells through organisms and ecosystems.",
    "health_and_medicine": "Human and animal health, clinical evidence, prevention, and care systems.",
    "agricultural_and_food_sciences": "Crops, soils, livestock, forests, fisheries, and food systems.",
    "environmental_and_climate_sciences": "Climate, ecosystems, environmental processes, and sustainability.",
    "engineering_sciences": "Designed systems, devices, infrastructure, production, and control.",
    "computing_and_information_sciences": "Computation, information, software, AI, and digital systems.",
    "social_sciences": "Societies, institutions, populations, economies, and collective behavior.",
    "behavioral_and_cognitive_sciences": "Individual behavior, cognition, language, learning, and decisions.",
    "interdisciplinary_sciences": "Research crossing disciplinary boundaries and integrating methods.",
}


def _normalize(value: object) -> object:
    if is_dataclass(value):
        return _normalize(asdict(value))
    if isinstance(value, dict):
        return {str(k): _normalize(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_normalize(v) for v in value]
    return value


def _canonical(value: object) -> bytes:
    return json.dumps(_normalize(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _slug(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,79}", value):
        raise ValueError("identifier must be a lowercase slug")
    return value


@dataclass(frozen=True)
class ResearchTrack:
    domain_id: str
    discipline_id: str
    objective: str
    research_questions: tuple[str, ...]
    status: str = "PLANNED"


@dataclass(frozen=True)
class ScienceCampaign:
    campaign_id: str
    domain_id: str
    title: str
    description: str
    disciplines: tuple[str, ...]
    tracks: tuple[ResearchTrack, ...]
    stages: tuple[str, ...]
    stage_states: tuple[tuple[str, str], ...]
    campaign_sha256: str
    status: str = "PLANNED"
    evidence_count: int = 0
    findings_count: int = 0
    proof_validity: str = PROOF_VALIDITY
    theorem_resolution: str = THEOREM_RESOLUTION
    claim_state_mutated: bool = False

    def payload(self) -> dict:
        return {k: v for k, v in asdict(self).items() if k != "campaign_sha256"}

    def validate(self) -> "ScienceCampaign":
        _slug(self.campaign_id)
        if self.domain_id not in SCIENCE_DOMAINS:
            raise ValueError("unknown science domain")
        if set(self.disciplines) != set(SCIENCE_DOMAINS[self.domain_id]):
            raise ValueError("campaign discipline coverage does not match registered domain catalog")
        if tuple(self.stages) != CAMPAIGN_STAGES:
            raise ValueError("campaign stage sequence mismatch")
        if set(dict(self.stage_states)) != set(CAMPAIGN_STAGES):
            raise ValueError("every campaign stage must have exactly one state")
        if any(state not in STAGE_STATES for _, state in self.stage_states):
            raise ValueError("unsupported stage state")
        if self.status != "PLANNED" or self.evidence_count != 0 or self.findings_count != 0:
            raise ValueError("campaign creation cannot fabricate execution, evidence, or findings")
        if (self.proof_validity, self.theorem_resolution, self.claim_state_mutated) != (
                PROOF_VALIDITY, THEOREM_RESOLUTION, False):
            raise ValueError("campaign cannot promote proof or theorem state")
        if self.campaign_sha256 != _digest(self.payload()):
            raise ValueError("campaign digest mismatch")
        return self


@dataclass(frozen=True)
class SciencePortfolio:
    portfolio_id: str
    title: str
    campaigns: tuple[ScienceCampaign, ...]
    domain_ids: tuple[str, ...]
    discipline_count: int
    campaign_count: int
    portfolio_sha256: str
    status: str = "PLANNED"

    def payload(self) -> dict:
        return {
            "portfolio_id": self.portfolio_id, "title": self.title,
            "campaigns": [asdict(x) for x in self.campaigns],
            "domain_ids": self.domain_ids, "discipline_count": self.discipline_count,
            "campaign_count": self.campaign_count, "status": self.status,
        }

    def validate(self) -> "SciencePortfolio":
        _slug(self.portfolio_id)
        for campaign in self.campaigns:
            campaign.validate()
        if self.domain_ids != tuple(SCIENCE_DOMAINS):
            raise ValueError("portfolio must include every registered science domain")
        if self.campaign_count != len(self.campaigns) or self.campaign_count != len(SCIENCE_DOMAINS):
            raise ValueError("campaign count mismatch")
        if self.discipline_count != sum(map(len, SCIENCE_DOMAINS.values())):
            raise ValueError("discipline count mismatch")
        if self.status != "PLANNED":
            raise ValueError("campaign portfolio creation does not execute research")
        if self.portfolio_sha256 != _digest(self.payload()):
            raise ValueError("portfolio digest mismatch")
        return self


def create_domain_campaign(domain_id: str, portfolio_id: str = "all-sciences-2026") -> ScienceCampaign:
    _slug(portfolio_id)
    if domain_id not in SCIENCE_DOMAINS:
        raise ValueError(f"unregistered science domain: {domain_id}")
    disciplines = SCIENCE_DOMAINS[domain_id]
    tracks = tuple(
        ResearchTrack(
            domain_id, discipline,
            f"Identify and test evidence-backed research opportunities in {discipline.replace('_', ' ')}.",
            ("What is established and independently supported?",
             "Which important uncertainties, contradictions, or structural gaps remain?",
             "What falsifiable hypotheses and reproducible tests could reduce those gaps?"),
        ) for discipline in disciplines
    )
    stage_states = tuple((stage, "PLANNED") for stage in CAMPAIGN_STAGES)
    campaign_id = f"{portfolio_id}-{domain_id.replace('_', '-')}"
    fields = dict(
        campaign_id=campaign_id, domain_id=domain_id,
        title=domain_id.replace("_", " ").title() + " Research Campaign",
        description=DOMAIN_DESCRIPTIONS[domain_id],
        disciplines=disciplines, tracks=tracks, stages=CAMPAIGN_STAGES,
        stage_states=stage_states, status="PLANNED", evidence_count=0,
        findings_count=0, proof_validity=PROOF_VALIDITY,
        theorem_resolution=THEOREM_RESOLUTION, claim_state_mutated=False,
    )
    campaign = ScienceCampaign(**fields, campaign_sha256=_digest(fields))
    return campaign.validate()


def create_all_sciences_campaign(portfolio_id: str = "all-sciences-2026") -> SciencePortfolio:
    """Create one planned campaign per domain and a track for each listed discipline."""
    _slug(portfolio_id)
    campaigns = tuple(create_domain_campaign(domain, portfolio_id) for domain in SCIENCE_DOMAINS)
    fields = dict(
        portfolio_id=portfolio_id, title="IMIA All-Sciences Research Campaign",
        campaigns=campaigns, domain_ids=tuple(SCIENCE_DOMAINS),
        discipline_count=sum(map(len, SCIENCE_DOMAINS.values())),
        campaign_count=len(campaigns), status="PLANNED",
    )
    portfolio = SciencePortfolio(**fields, portfolio_sha256=_digest(fields))
    return portfolio.validate()


def campaign_dashboard(portfolio: SciencePortfolio) -> dict:
    portfolio.validate()
    return {
        "portfolio_id": portfolio.portfolio_id,
        "status": portfolio.status,
        "campaign_count": portfolio.campaign_count,
        "discipline_count": portfolio.discipline_count,
        "planned_campaigns": [c.campaign_id for c in portfolio.campaigns],
        "stage_count_per_campaign": len(CAMPAIGN_STAGES),
        "planned_stage_instances": portfolio.campaign_count * len(CAMPAIGN_STAGES),
        "evidence_count": sum(c.evidence_count for c in portfolio.campaigns),
        "findings_count": sum(c.findings_count for c in portfolio.campaigns),
        "execution_claimed": False,
        "proof_validity": PROOF_VALIDITY,
        "theorem_resolution": THEOREM_RESOLUTION,
    }


def portfolio_manifest(portfolio: SciencePortfolio) -> dict:
    """Return a JSON-serializable campaign plan with no invented research results."""
    portfolio.validate()
    return asdict(portfolio)
