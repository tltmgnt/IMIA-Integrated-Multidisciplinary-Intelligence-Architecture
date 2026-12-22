from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

@dataclass(frozen=True)
class Claim:
    id: str
    statement: str
    valid_from: datetime
    recorded_at: datetime
    valid_until: datetime | None = None
    dependencies: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()

    def __post_init__(self):
        for t in (self.valid_from, self.recorded_at, self.valid_until):
            if t is not None and t.utcoffset() is None:
                raise ValueError("timezone-aware timestamps required")
        if self.valid_until is not None and self.valid_until <= self.valid_from:
            raise ValueError("empty validity interval")
        if not self.id or not self.statement:
            raise ValueError("id and statement required")

def replay(claims: Iterable[Claim], valid_at: datetime, known_at: datetime):
    if valid_at.utcoffset() is None or known_at.utcoffset() is None:
        raise ValueError("timezone-aware timestamps required")
    return tuple(c for c in claims if c.recorded_at <= known_at
                 and c.valid_from <= valid_at
                 and (c.valid_until is None or valid_at < c.valid_until))

def affected(claims: Iterable[Claim], changed: str):
    claims = tuple(claims)
    seen = {changed}
    while True:
        new = {c.id for c in claims if any(d in seen for d in c.dependencies)}
        if new <= seen:
            return seen - {changed}
        seen.update(new)
