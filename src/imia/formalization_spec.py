"""Structured, unverified mathematical formalization specifications."""
from dataclasses import dataclass
import re

FIELDS = ("objects", "definitions", "hypotheses", "quantifiers", "conclusion",
          "lemmas", "verification_targets")

@dataclass(frozen=True)
class FormalizationSpec:
    problem_id: str
    source_sha256: str
    obligation_id: str
    status: str = "DRAFT"
    objects: tuple[str, ...] = ()
    definitions: tuple[str, ...] = ()
    hypotheses: tuple[str, ...] = ()
    quantifiers: tuple[str, ...] = ()
    conclusion: tuple[str, ...] = ()
    lemmas: tuple[str, ...] = ()
    verification_targets: tuple[str, ...] = ()

    def validate(self) -> None:
        if not self.problem_id or not self.obligation_id:
            raise ValueError("missing identity")
        if not re.fullmatch(r"[0-9a-f]{64}", self.source_sha256):
            raise ValueError("invalid source digest")
        if self.status != "DRAFT":
            raise ValueError("only draft specifications are supported")
        for field in FIELDS:
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(
                not isinstance(v, str) or not v.strip() for v in values
            ):
                raise ValueError("invalid field: " + field)

    def missing_fields(self) -> list[str]:
        self.validate()
        return [field for field in FIELDS if not getattr(self, field)]


def draft_from_obligation(item: dict) -> FormalizationSpec:
    if item.get("state") != "REVIEW_REQUIRED":
        raise ValueError("expected review-required obligation")
    spec = FormalizationSpec(problem_id=item["problem_id"],
                             source_sha256=item["source_sha256"],
                             obligation_id=item["id"])
    spec.validate()
    return spec
