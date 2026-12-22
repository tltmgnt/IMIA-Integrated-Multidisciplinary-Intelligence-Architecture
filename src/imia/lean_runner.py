"""Run a caller-selected Lean executable on explicitly composed source.

Only use trusted local inputs and executables. This is not a sandbox.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def lean_source(theorem: bytes, candidate: bytes) -> bytes:
    """The theorem is a Lean source prefix ending immediately before the proof."""
    return theorem + candidate + b"\n"


@dataclass(frozen=True)
class LeanRun:
    source_sha256: str
    candidate_sha256: str
    theorem_sha256: str
    returncode: int | None
    stdout: str
    stderr: str
    timed_out: bool

    @property
    def successful(self):
        return self.returncode == 0 and not self.timed_out

    def result_bytes(self):
        from dataclasses import asdict
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()


def run_lean(theorem: bytes, candidate: bytes, *, executable: str,
             timeout_seconds: float = 30) -> LeanRun:
    """Execute Lean on a temporary file. Missing executable raises OSError."""
    if not executable or timeout_seconds <= 0:
        raise ValueError("executable and positive timeout required")
    source = lean_source(theorem, candidate)
    with tempfile.TemporaryDirectory(prefix="imia-lean-") as directory:
        path = Path(directory) / "Candidate.lean"
        path.write_bytes(source)
        try:
            p = subprocess.run([executable, str(path)], capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=timeout_seconds, check=False, cwd=directory)
            return LeanRun(digest(source), digest(candidate), digest(theorem),
                           p.returncode, p.stdout, p.stderr, False)
        except subprocess.TimeoutExpired:
            return LeanRun(digest(source), digest(candidate), digest(theorem),
                           None, "", "Lean execution timed out", True)


def assess_lean_result(run: LeanRun, *, theorem: bytes, candidate: bytes,
                       result: bytes) -> tuple[str, ...]:
    """Check recorded result bytes and exact source identities, not authenticity."""
    errors = []
    if run.theorem_sha256 != digest(theorem):
        errors.append("theorem mismatch")
    if run.candidate_sha256 != digest(candidate):
        errors.append("candidate mismatch")
    if run.source_sha256 != digest(lean_source(theorem, candidate)):
        errors.append("source mismatch")
    if run.result_bytes() != result:
        errors.append("result mismatch")
    if not run.successful:
        errors.append("Lean execution unsuccessful")
    return tuple(errors)
