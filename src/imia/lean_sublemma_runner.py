"""Run Lean checks bound to a reviewed mathematical specification manifest."""
from __future__ import annotations
import argparse, hashlib, json, re, subprocess, tempfile
from datetime import datetime
from pathlib import Path
from typing import Any
SCHEMA="imia.lean.sublemma-check.v2"
SPEC_SCHEMA="imia.reviewed-lean-specification.v1"
_FORBIDDEN=re.compile(r"\b(?:sorry|admit|axiom)\b")
_IDENT=re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")
_SHA=re.compile(r"^[0-9a-f]{64}$")
def _hash(raw: bytes) -> str: return hashlib.sha256(raw).hexdigest()
def _manifest(value: dict[str,Any] | str | Path) -> dict[str,Any]:
    spec=value if isinstance(value,dict) else json.loads(Path(value).read_text(encoding="utf-8"))
    if type(spec) is not dict or spec.get("schema")!=SPEC_SCHEMA: raise ValueError("unsupported reviewed specification schema")
    fields=("specification_id","target_claim_id","theorem_name","source_path","source_sha256","proposition","reviewer","reviewed_at","review_attestation")
    for key in fields:
        if not isinstance(spec.get(key),str) or not spec[key].strip(): raise ValueError(f"specification.{key} is required")
    if not _SHA.fullmatch(spec["source_sha256"]): raise ValueError("source_sha256 must be lowercase SHA-256")
    if not _IDENT.fullmatch(spec["theorem_name"]): raise ValueError("invalid theorem identifier")
    try: datetime.fromisoformat(spec["reviewed_at"].replace("Z","+00:00"))
    except ValueError: raise ValueError("reviewed_at must be ISO-8601") from None
    if len(spec["proposition"])>20000: raise ValueError("proposition too long")
    if len(spec["review_attestation"])<20: raise ValueError("review_attestation must attest statement/source correspondence")
    return spec
def verify_sublemma(source_path: str|Path, *, project_dir: str|Path,
                    approved_specification: dict[str,Any]|str|Path,
                    timeout_seconds: int=120) -> dict[str,Any]:
    spec=_manifest(approved_specification)
    if type(timeout_seconds) is not int or not 1<=timeout_seconds<=600: raise ValueError("timeout_seconds must be 1..600")
    project=Path(project_dir).resolve(strict=True); source=Path(source_path).resolve(strict=True)
    if not (project/"lakefile.lean").is_file(): raise ValueError("project_dir must contain lakefile.lean")
    if not source.is_file() or not source.is_relative_to(project): raise ValueError("source must be inside Lean project")
    rel=source.relative_to(project).as_posix()
    if rel!=spec["source_path"]: raise ValueError("source path does not match reviewed specification")
    raw=source.read_bytes()
    if not raw or len(raw)>512000: raise ValueError("source must be nonempty and <=512000 bytes")
    digest=_hash(raw)
    if digest!=spec["source_sha256"]: raise ValueError("source SHA-256 does not match reviewed specification")
    text=raw.decode("utf-8")
    if _FORBIDDEN.search(text): raise ValueError("source contains forbidden proof escape: sorry, admit, or axiom")
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",suffix=".lean",prefix=".imia-check-",dir=source.parent,delete=False) as f:
        check=Path(f.name); f.write(text); f.write(f"\n#print axioms {spec['theorem_name']}\n")
    try:
        cmd=["lake","env","lean",str(check.relative_to(project))]
        try: result=subprocess.run(cmd,cwd=project,capture_output=True,text=True,timeout=timeout_seconds,check=False)
        except subprocess.TimeoutExpired as e:
            return {"schema":SCHEMA,"status":"TIMEOUT","specification_id":spec["specification_id"],"target_claim_id":spec["target_claim_id"],"theorem_name":spec["theorem_name"],"source_sha256":digest,"proof_registry_mutated":False,"claim_promoted":False,"millennium_problem_solved":False}
        output=(result.stdout or "")+"\n"+(result.stderr or "")
        return {"schema":SCHEMA,"status":"LEAN_ACCEPTED" if result.returncode==0 else "LEAN_REJECTED","specification_id":spec["specification_id"],"target_claim_id":spec["target_claim_id"],"theorem_name":spec["theorem_name"],"proposition":spec["proposition"],"reviewer":spec["reviewer"],"reviewed_at":spec["reviewed_at"],"review_attestation":spec["review_attestation"],"source_path":rel,"source_sha256":digest,"return_code":result.returncode,"axiom_report_line":next((x.strip() for x in output.splitlines() if "depends on axioms:" in x or "does not depend on any axioms" in x),None),"stdout":result.stdout,"stderr":result.stderr,"proof_registry_mutated":False,"claim_promoted":False,"millennium_problem_solved":False,"limitations":["Lean acceptance validates only the encoded declaration.","Reviewer attestation is not cryptographic identity or semantic equivalence proof.","Inspect assumptions, imports, and axiom report.","Lean execution is not sandboxed; only trusted reviewed source may run."]}
    finally: check.unlink(missing_ok=True)
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("source",type=Path); p.add_argument("--project-dir",type=Path,default=Path("formal/lean")); p.add_argument("--specification",type=Path,required=True); p.add_argument("--timeout",type=int,default=120); p.add_argument("--output",type=Path); a=p.parse_args()
    result=verify_sublemma(a.source,project_dir=a.project_dir,approved_specification=a.specification,timeout_seconds=a.timeout); data=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output: a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(data,encoding="utf-8")
    else: print(data)
    if result["status"]!="LEAN_ACCEPTED": raise SystemExit(1)
if __name__=="__main__": main()
