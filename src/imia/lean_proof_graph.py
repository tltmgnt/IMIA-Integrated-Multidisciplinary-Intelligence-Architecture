"""M48: extract direct references among selected Lean declaration bodies.

Trusted reviewed sources only. This is a selected syntactic graph, not a
proof of necessity, and the Lean subprocess is not sandboxed.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from imia.lean_sublemma_runner import _manifest, _FORBIDDEN

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*")
PREFIX = "IMIA48|"

# Lean must be imported by the reviewed source. Traverse expression bodies,
# not pretty-printed proof text. The selected names are fully qualified.
AUDIT = r"""
namespace IMIA48Audit
open Lean Elab Command
private partial def refs : Expr → List Name
  | .const n _ => [n]
  | .app f a => refs f ++ refs a
  | .lam _ t b _ => refs t ++ refs b
  | .forallE _ t b _ => refs t ++ refs b
  | .letE _ t v b _ => refs t ++ refs v ++ refs b
  | .mdata _ e => refs e
  | .proj _ _ e => refs e
  | _ => []
run_cmd do
  let env ← getEnv
  let names : List Name := NAMES
  for n in names do
    let some ci := env.find? n | throwError "missing selected declaration"
    let body ← match ci with
      | .thmInfo v => pure v.value
      | .defnInfo v => pure v.value
      | .opaqueInfo v => pure v.value
      | _ => throwError "selected declaration has no inspectable body"
    liftIO <| IO.println ("IMIA48|NODE|" ++ n.toString)
    let used := (refs body).eraseDups
    for d in names do
      if used.contains d then
        liftIO <| IO.println ("IMIA48|EDGE|" ++ n.toString ++ "|" ++ d.toString)
  liftIO <| IO.println "IMIA48|END"
end IMIA48Audit
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse_graph(output, names):
    """Strictly parse the selected-node protocol; reject duplicate markers."""
    nodes, edges, ended = set(), set(), False
    for line in output.splitlines():
        if not line.startswith(PREFIX):
            continue
        if ended:
            raise ValueError("marker after end")
        parts = line.split("|")
        if parts == ["IMIA48", "END"]:
            ended = True
        elif len(parts) == 3 and parts[1] == "NODE":
            n = parts[2]
            if n not in names or n in nodes:
                raise ValueError("unexpected or duplicate node")
            nodes.add(n)
        elif len(parts) == 4 and parts[1] == "EDGE":
            edge = tuple(parts[2:])
            if any(n not in names for n in edge) or edge in edges:
                raise ValueError("unexpected or duplicate edge")
            edges.add(edge)
        else:
            raise ValueError("invalid audit marker")
    if not ended or nodes != set(names):
        raise ValueError("incomplete audit output")
    return {n: sorted(d for s, d in edges if s == n) for n in sorted(nodes)}


def extract_graph(source_path, *, project_dir, approved_specification,
                  names, timeout_seconds=120):
    spec = _manifest(approved_specification)
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 600:
        raise ValueError("timeout must be 1..600 seconds")
    if (not isinstance(names, list) or not 1 <= len(names) <= 100
            or any(not isinstance(n, str) or not NAME.fullmatch(n) for n in names)
            or len(set(names)) != len(names) or spec["theorem_name"] not in names):
        raise ValueError("provide 1..100 distinct qualified names including root")
    project = Path(project_dir).resolve(strict=True)
    source = Path(source_path).resolve(strict=True)
    if not (project / "lakefile.lean").is_file() or not source.is_relative_to(project):
        raise ValueError("source must be inside a Lake project")
    if source.relative_to(project).as_posix() != spec["source_path"]:
        raise ValueError("source path mismatch")
    raw = source.read_bytes()
    if not raw or len(raw) > 512000 or digest(raw) != spec["source_sha256"]:
        raise ValueError("source size or reviewed digest mismatch")
    text = raw.decode("utf-8")
    if _FORBIDDEN.search(text):
        raise ValueError("forbidden proof escape")
    audit = AUDIT.replace("NAMES", "[" + ", ".join("`" + n for n in names) + "]")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".lean",
                                     prefix=".imia48-", dir=source.parent, delete=False) as f:
        path = Path(f.name)
        f.write(text + "\n" + audit)
    try:
        result = subprocess.run(["lake", "env", "lean", str(path.relative_to(project))],
                                cwd=project, capture_output=True, text=True,
                                timeout=timeout_seconds, check=False)
        if result.returncode != 0:
            raise ValueError("Lean audit failed: " + result.stderr[-2000:] + result.stdout[-2000:])
        graph = parse_graph(result.stdout, names)
    finally:
        path.unlink(missing_ok=True)
    payload = {"schema": "imia.lean-selected-proof-graph/1.0",
               "root": spec["theorem_name"], "source_sha256": digest(raw),
               "audit_sha256": digest(audit.encode()), "dependencies": graph,
               "scope": "selected declaration bodies; direct syntactic references",
               "logical_necessity_proven": False, "claim_promoted": False,
               "human_review_required": True}
    payload["evidence_sha256"] = digest(json.dumps(payload, sort_keys=True,
                                                    separators=(",", ":")).encode())
    return payload
