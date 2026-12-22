"""Orchestrate isolated research campaigns for the six open Millennium Problems.

Campaign records are planning and evidence-management artifacts. They do not
execute research agents, validate evidence contents, or resolve any theorem.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re

from .millennium_adapters import OPEN, create_research_spec, get_problem_adapter

TRACK_STATES = frozenset({"NOT_STARTED", "PLANNED", "IN_PROGRESS",
                          "EVIDENCE_RECORDED", "BLOCKED", "INCONCLUSIVE"})
CAMPAIGN_STATES = frozenset({"PLANNED", "ACTIVE", "BLOCKED", "INCONCLUSIVE",
                             "EVIDENCE_RECORDED"})


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _required(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")


def _sha(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(name + " must be lowercase SHA-256")


@dataclass(frozen=True)
class CampaignTrack:
    track_id: str
    name: str
    required_evidence: tuple[str, ...]
    status: str
    evidence_sha256: str
    notes: str
    record_sha256: str

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "record_sha256"}

    def validate(self):
        _required(self.track_id, "track_id")
        _required(self.name, "name")
        if not self.required_evidence or any(not x.strip() for x in self.required_evidence):
            raise ValueError("track requires evidence criteria")
        if self.status not in TRACK_STATES:
            raise ValueError("unsupported track status")
        if self.status == "EVIDENCE_RECORDED":
            _sha(self.evidence_sha256, "evidence_sha256")
        elif self.evidence_sha256:
            _sha(self.evidence_sha256, "evidence_sha256")
        if self.record_sha256 != _digest(self.payload()):
            raise ValueError("track digest mismatch")


@dataclass(frozen=True)
class ResearchCampaign:
    campaign_id: str
    problem_id: str
    problem_title: str
    problem_status: str
    research_question: str
    conjecture_or_target: str
    scope_boundary: str
    spec_sha256: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    tracks: tuple[CampaignTrack, ...]
    campaign_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

    def payload(self):
        return {k: v for k, v in asdict(self).items() if k != "campaign_sha256"}


@dataclass(frozen=True)
class CampaignRegistry:
    registry_id: str
    campaigns: tuple[ResearchCampaign, ...]
    registry_sha256: str


@dataclass(frozen=True)
class CampaignAssessment:
    campaign_id: str
    problem_id: str
    campaign_state: str
    total_tracks: int
    completed_tracks: int
    blocked_tracks: int
    evidence_coverage: float
    track_statuses: tuple[tuple[str, str], ...]
    assessment_sha256: str


@dataclass(frozen=True)
class CampaignPortfolioReport:
    portfolio_id: str
    campaign_assessments: tuple[CampaignAssessment, ...]
    open_problem_count: int
    active_campaign_count: int
    problem_coverage: tuple[str, ...]
    uncovered_problem_ids: tuple[str, ...]
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False


def _track(name, criteria):
    item = CampaignTrack(name, name, tuple(criteria), "NOT_STARTED", "", "", "")
    return CampaignTrack(**{**item.payload(), "record_sha256": _digest(item.payload())})


def _campaign_digest(campaign):
    return _digest(campaign.payload())


def create_campaign_registry(registry_id):
    _required(registry_id, "registry_id")
    return CampaignRegistry(registry_id, (), _digest({"registry_id": registry_id, "campaigns": []}))


def validate_campaign_registry(registry):
    if not isinstance(registry, CampaignRegistry):
        raise ValueError("CampaignRegistry required")
    _required(registry.registry_id, "registry_id")
    ids = set()
    for campaign in registry.campaigns:
        validate_campaign(campaign)
        if campaign.campaign_id in ids:
            raise ValueError("duplicate campaign_id")
        ids.add(campaign.campaign_id)
    expected = _digest({"registry_id": registry.registry_id,
                        "campaigns": [asdict(x) for x in registry.campaigns]})
    if registry.registry_sha256 != expected:
        raise ValueError("campaign registry digest mismatch")


def validate_campaign(campaign):
    if not isinstance(campaign, ResearchCampaign):
        raise ValueError("ResearchCampaign required")
    adapter = get_problem_adapter(campaign.problem_id)
    if adapter.status != OPEN or campaign.problem_status != OPEN:
        raise ValueError("campaign orchestration accepts only open Millennium Problems")
    for name in ("campaign_id", "research_question", "conjecture_or_target",
                 "statement_id"):
        _required(getattr(campaign, name), name)
    for name in ("spec_sha256", "statement_sha256", "source_sha256"):
        _sha(getattr(campaign, name), name)
    if isinstance(campaign.statement_version, bool) or not isinstance(campaign.statement_version, int) or campaign.statement_version < 1:
        raise ValueError("statement_version must be positive")
    if campaign.proof_validity != "NOT_VERIFIED" or campaign.theorem_resolution != "NOT_ASSESSED" or campaign.claim_state_mutated:
        raise ValueError("campaign cannot promote proof status or mutate claim state")
    if tuple(x.name for x in campaign.tracks) != adapter.research_tracks:
        raise ValueError("campaign tracks must match canonical problem adapter")
    for track in campaign.tracks:
        track.validate()
    if campaign.campaign_sha256 != _campaign_digest(campaign):
        raise ValueError("campaign digest mismatch")


def _replace_campaign(registry, campaign):
    validate_campaign_registry(registry)
    items = list(registry.campaigns)
    index = next((i for i, x in enumerate(items) if x.campaign_id == campaign.campaign_id), None)
    if index is None:
        raise ValueError("unknown campaign_id")
    items[index] = campaign
    result = CampaignRegistry(registry.registry_id, tuple(items), "")
    result = CampaignRegistry(result.registry_id, result.campaigns,
        _digest({"registry_id": result.registry_id, "campaigns": [asdict(x) for x in result.campaigns]}))
    validate_campaign_registry(result)
    return result


def register_campaign(registry, *, campaign_id, problem_id, research_question,
    conjecture_or_target, statement_id, statement_version, statement_sha256,
    source_sha256):
    validate_campaign_registry(registry)
    _required(campaign_id, "campaign_id")
    if any(x.campaign_id == campaign_id for x in registry.campaigns):
        raise ValueError("duplicate campaign_id")
    adapter = get_problem_adapter(problem_id)
    if adapter.status != OPEN:
        raise ValueError("solved Millennium problems cannot be opened as active campaigns")
    spec = create_research_spec(problem_id, spec_id=campaign_id,
        research_question=research_question, conjecture_or_target=conjecture_or_target)
    for name, value in (("statement_sha256", statement_sha256), ("source_sha256", source_sha256)):
        _sha(value, name)
    if isinstance(statement_version, bool) or not isinstance(statement_version, int) or statement_version < 1:
        raise ValueError("statement_version must be positive")
    tracks = tuple(_track(name, adapter.required_evidence) for name in adapter.research_tracks)
    item = ResearchCampaign(campaign_id, problem_id, adapter.title, adapter.status,
        research_question, conjecture_or_target, adapter.known_boundary, spec.spec_sha256,
        statement_id, statement_version, statement_sha256, source_sha256, tracks, "")
    item = ResearchCampaign(**{**item.payload(), "campaign_sha256": _campaign_digest(item)})
    validate_campaign(item)
    result = CampaignRegistry(registry.registry_id, registry.campaigns + (item,), "")
    result = CampaignRegistry(result.registry_id, result.campaigns,
        _digest({"registry_id": result.registry_id, "campaigns": [asdict(x) for x in result.campaigns]}))
    validate_campaign_registry(result)
    return result


def update_campaign_track(registry, *, campaign_id, track_id, status,
                          evidence_sha256="", notes=""):
    validate_campaign_registry(registry)
    campaign = next((x for x in registry.campaigns if x.campaign_id == campaign_id), None)
    if campaign is None:
        raise ValueError("unknown campaign_id")
    if status not in TRACK_STATES:
        raise ValueError("unsupported track status")
    if status == "EVIDENCE_RECORDED":
        _sha(evidence_sha256, "evidence_sha256")
    elif evidence_sha256:
        _sha(evidence_sha256, "evidence_sha256")
    tracks = list(campaign.tracks)
    index = next((i for i, x in enumerate(tracks) if x.track_id == track_id), None)
    if index is None:
        raise ValueError("unknown track_id")
    old = tracks[index]
    updated = CampaignTrack(old.track_id, old.name, old.required_evidence,
                            status, evidence_sha256, notes, "")
    tracks[index] = CampaignTrack(**{**updated.payload(),
                                      "record_sha256": _digest(updated.payload())})
    provisional = ResearchCampaign(**{**campaign.payload(), "tracks": tuple(tracks),
                                      "campaign_sha256": ""})
    updated_campaign = ResearchCampaign(**{**provisional.payload(),
                                            "campaign_sha256": _campaign_digest(provisional)})
    return _replace_campaign(registry, updated_campaign)


def assess_campaign(campaign):
    validate_campaign(campaign)
    states = tuple((x.track_id, x.status) for x in campaign.tracks)
    completed = sum(x.status == "EVIDENCE_RECORDED" for x in campaign.tracks)
    blocked = sum(x.status == "BLOCKED" for x in campaign.tracks)
    coverage = completed / len(campaign.tracks)
    if blocked:
        state = "BLOCKED"
    elif completed == len(campaign.tracks):
        state = "EVIDENCE_RECORDED"
    elif completed:
        state = "ACTIVE"
    elif any(x.status in {"IN_PROGRESS", "INCONCLUSIVE"} for x in campaign.tracks):
        state = "INCONCLUSIVE" if any(x.status == "INCONCLUSIVE" for x in campaign.tracks) else "ACTIVE"
    else:
        state = "PLANNED"
    provisional = CampaignAssessment(campaign.campaign_id, campaign.problem_id,
        state, len(campaign.tracks), completed, blocked, coverage, states, "")
    return CampaignAssessment(**{**asdict(provisional),
                                  "assessment_sha256": _digest(asdict(provisional))})


def build_portfolio_report(portfolio_id, registry):
    _required(portfolio_id, "portfolio_id")
    validate_campaign_registry(registry)
    assessments = tuple(assess_campaign(x) for x in registry.campaigns)
    covered = tuple(sorted({x.problem_id for x in registry.campaigns}))
    from .millennium_adapters import list_problem_adapters
    open_ids = tuple(x.problem_id for x in list_problem_adapters(include_solved=False))
    provisional = CampaignPortfolioReport(portfolio_id, assessments, len(open_ids),
        sum(x.campaign_state in {"ACTIVE", "BLOCKED", "INCONCLUSIVE", "EVIDENCE_RECORDED"} for x in assessments),
        covered, tuple(x for x in open_ids if x not in covered), "", "NOT_VERIFIED",
        "NOT_ASSESSED", False)
    return CampaignPortfolioReport(**{**asdict(provisional),
                                      "report_sha256": _digest(asdict(provisional))})


def validate_portfolio_report(report):
    if not isinstance(report, CampaignPortfolioReport):
        raise ValueError("CampaignPortfolioReport required")
    if report.proof_validity != "NOT_VERIFIED" or report.theorem_resolution != "NOT_ASSESSED" or report.claim_state_mutated:
        raise ValueError("portfolio cannot promote theorem state")
    for item in report.campaign_assessments:
        if item.campaign_state not in CAMPAIGN_STATES:
            raise ValueError("unsupported campaign state")
        if _digest({**asdict(item), "assessment_sha256": ""}) != item.assessment_sha256:
            raise ValueError("campaign assessment digest mismatch")
    if _digest({**asdict(report), "report_sha256": ""}) != report.report_sha256:
        raise ValueError("portfolio report digest mismatch")
