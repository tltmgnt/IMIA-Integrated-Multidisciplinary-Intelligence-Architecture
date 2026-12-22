"""Execution-backed Lean replay receipts for Milestone 197.

Runs the exact registered source through Lean, records process evidence, and
HMAC-authenticates a receipt bound to statement/source/project/toolchain and
runner/environment identities. The process is not sandboxed; HMAC is shared-key
authentication, not proof of real-world identity or mathematical truth.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib, hmac, json, re, shutil, subprocess, tempfile
from pathlib import Path
from typing import Mapping, Iterable

from .end_to_end_millennium_validation import OPEN_PROBLEM_IDS

SHA = re.compile(r"^[0-9a-f]{64}$")
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_'.]*$")

def _bytes(value): return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
def _hash(value: bytes): return hashlib.sha256(value).hexdigest()
def _digest(value): return _hash(_bytes(value))
def _required(value, name):
    if not isinstance(value, str) or not value.strip(): raise ValueError(name + " is required")
def _sha(value, name):
    if not isinstance(value, str) or not SHA.fullmatch(value): raise ValueError(name + " must be lowercase SHA-256")

@dataclass(frozen=True)
class ReplayRequest:
    replay_id: str
    nonce: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    candidate_id: str
    theorem_name: str
    source_sha256: str
    project_manifest_sha256: str
    toolchain_manifest_sha256: str
    command: tuple[str, ...]
    runner_id: str
    organization: str
    environment_id: str
    environment_sha256: str
    timeout_seconds: int = 120

    def validate(self):
        for k in ("replay_id","nonce","problem_id","statement_id","candidate_id","theorem_name","runner_id","organization","environment_id"): _required(getattr(self,k),k)
        if self.problem_id not in OPEN_PROBLEM_IDS: raise ValueError("only canonical open Millennium problems are eligible")
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version < 1: raise ValueError("statement_version must be positive")
        if not IDENT.fullmatch(self.theorem_name): raise ValueError("invalid theorem_name")
        for k in ("statement_sha256","source_sha256","project_manifest_sha256","toolchain_manifest_sha256","environment_sha256"): _sha(getattr(self,k),k)
        if not isinstance(self.command,tuple) or not self.command or any(not isinstance(x,str) or not x.strip() for x in self.command): raise ValueError("command must be a non-empty tuple")
        if isinstance(self.timeout_seconds,bool) or not isinstance(self.timeout_seconds,int) or not 1 <= self.timeout_seconds <= 1800: raise ValueError("timeout_seconds must be 1..1800")

@dataclass(frozen=True)
class ReplayReceipt:
    replay_id: str
    nonce: str
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    candidate_id: str
    theorem_name: str
    source_sha256: str
    project_manifest_sha256: str
    toolchain_manifest_sha256: str
    command_sha256: str
    executable_sha256: str
    runner_id: str
    organization: str
    environment_id: str
    environment_sha256: str
    started_at_utc: str
    completed_at_utc: str
    returncode: int | None
    timed_out: bool
    stdout_sha256: str
    stderr_sha256: str
    key_id: str
    signature_hmac_sha256: str
    def unsigned(self): return {k:v for k,v in asdict(self).items() if k!="signature_hmac_sha256"}
    def validate(self):
        for k in ("replay_id","nonce","problem_id","statement_id","candidate_id","theorem_name","runner_id","organization","environment_id","started_at_utc","completed_at_utc","key_id"): _required(getattr(self,k),k)
        if self.problem_id not in OPEN_PROBLEM_IDS: raise ValueError("unknown open problem")
        if isinstance(self.statement_version,bool) or not isinstance(self.statement_version,int) or self.statement_version < 1: raise ValueError("invalid statement version")
        if self.returncode is not None and (isinstance(self.returncode,bool) or not isinstance(self.returncode,int)): raise ValueError("invalid return code")
        if not isinstance(self.timed_out,bool): raise ValueError("timed_out must be boolean")
        for k in ("statement_sha256","source_sha256","project_manifest_sha256","toolchain_manifest_sha256","command_sha256","executable_sha256","environment_sha256","stdout_sha256","stderr_sha256","signature_hmac_sha256"): _sha(getattr(self,k),k)
        for k in ("started_at_utc","completed_at_utc"):
            try: dt=datetime.fromisoformat(getattr(self,k).replace("Z","+00:00"))
            except ValueError as e: raise ValueError(k+" must be ISO-8601") from e
            if dt.tzinfo is None: raise ValueError(k+" must include timezone")

@dataclass(frozen=True)
class ReplayAssessment:
    replay_id: str
    authenticated: bool
    execution_accepted: bool
    exact_binding: bool
    blockers: tuple[str,...]
    receipt_sha256: str

@dataclass(frozen=True)
class IndependentReplayReport:
    problem_id: str
    statement_id: str
    statement_version: int
    statement_sha256: str
    source_sha256: str
    project_manifest_sha256: str
    toolchain_manifest_sha256: str
    assessments: tuple[ReplayAssessment,...]
    runner_count: int
    organization_count: int
    environment_count: int
    decision: str
    report_sha256: str
    proof_validity: str = "NOT_VERIFIED"
    theorem_resolution: str = "NOT_ASSESSED"
    claim_state_mutated: bool = False

def execute_replay(request: ReplayRequest, *, source_bytes: bytes, project_manifest_bytes: bytes,
                   toolchain_manifest_bytes: bytes, project_dir: str|Path,
                   shared_secret: bytes, key_id: str) -> ReplayReceipt:
    """Execute Lean once. Run only trusted code: subprocess is not sandboxed."""
    request.validate()
    for data,name,digest in ((source_bytes,"source",request.source_sha256),(project_manifest_bytes,"project manifest",request.project_manifest_sha256),(toolchain_manifest_bytes,"toolchain manifest",request.toolchain_manifest_sha256)):
        if not isinstance(data,bytes) or not data: raise ValueError(name+" bytes are required")
        if _hash(data)!=digest: raise ValueError(name+" digest mismatch")
    if not isinstance(shared_secret,bytes) or len(shared_secret)<32: raise ValueError("shared_secret must be at least 32 bytes")
    _required(key_id,"key_id")
    root=Path(project_dir).resolve(strict=True)
    executable=shutil.which(request.command[0])
    if executable is None: raise FileNotFoundError(request.command[0])
    exe_sha=_hash(Path(executable).read_bytes())
    check=source_bytes+b"\n#print axioms "+request.theorem_name.encode("ascii")+b"\n"
    started=datetime.now(timezone.utc).isoformat()
    code=None; timed=False; out=""; err=""
    with tempfile.NamedTemporaryFile(mode="wb",suffix=".lean",prefix=".imia-replay-",dir=root,delete=False) as f:
        path=Path(f.name); f.write(check)
    try:
        rel=path.relative_to(root).as_posix()
        try:
            p=subprocess.run(request.command+(rel,),cwd=root,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=request.timeout_seconds,check=False)
            code,out,err=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as e:
            timed=True
            out=e.stdout.decode(errors="replace") if isinstance(e.stdout,bytes) else (e.stdout or "")
            err=e.stderr.decode(errors="replace") if isinstance(e.stderr,bytes) else (e.stderr or "")
            err += "\nLean execution timed out"
    finally: path.unlink(missing_ok=True)
    fields=dict(replay_id=request.replay_id,nonce=request.nonce,problem_id=request.problem_id,statement_id=request.statement_id,statement_version=request.statement_version,statement_sha256=request.statement_sha256,candidate_id=request.candidate_id,theorem_name=request.theorem_name,source_sha256=request.source_sha256,project_manifest_sha256=request.project_manifest_sha256,toolchain_manifest_sha256=request.toolchain_manifest_sha256,command_sha256=_hash(_bytes(request.command)),executable_sha256=exe_sha,runner_id=request.runner_id,organization=request.organization,environment_id=request.environment_id,environment_sha256=request.environment_sha256,started_at_utc=started,completed_at_utc=datetime.now(timezone.utc).isoformat(),returncode=code,timed_out=timed,stdout_sha256=_hash(out.encode()),stderr_sha256=_hash(err.encode()),key_id=key_id,signature_hmac_sha256="0"*64)
    provisional=ReplayReceipt(**fields)
    signature=hmac.new(shared_secret,_bytes(provisional.unsigned()),hashlib.sha256).hexdigest()
    receipt=ReplayReceipt(**{**fields,"signature_hmac_sha256":signature})
    receipt.validate()
    return receipt

def assess_replay(receipt: ReplayReceipt, *, expected: ReplayRequest, trusted_keys: Mapping[str,bytes]) -> ReplayAssessment:
    receipt.validate(); expected.validate()
    key=trusted_keys.get(receipt.key_id) if isinstance(trusted_keys,Mapping) else None
    authenticated=isinstance(key,bytes) and len(key)>=32 and hmac.compare_digest(hmac.new(key,_bytes(receipt.unsigned()),hashlib.sha256).hexdigest(),receipt.signature_hmac_sha256)
    blockers=[]
    if not authenticated: blockers.append("REPLAY_SIGNATURE_NOT_AUTHENTICATED")
    fields=("replay_id","nonce","problem_id","statement_id","statement_version","statement_sha256","candidate_id","theorem_name","source_sha256","project_manifest_sha256","toolchain_manifest_sha256","runner_id","organization","environment_id","environment_sha256")
    mismatch=[k for k in fields if getattr(receipt,k)!=getattr(expected,k)]
    if receipt.command_sha256!=_hash(_bytes(expected.command)): mismatch.append("command_sha256")
    if mismatch: blockers.append("REPLAY_BINDING_MISMATCH:"+",".join(mismatch))
    if receipt.returncode!=0 or receipt.timed_out: blockers.append("LEAN_EXECUTION_FAILED_OR_TIMED_OUT")
    return ReplayAssessment(receipt.replay_id,authenticated,receipt.returncode==0 and not receipt.timed_out,not mismatch,tuple(blockers),_digest(receipt.unsigned()))

def evaluate_independent_replays(problem_id: str, statement_id: str, statement_version: int,
        statement_sha256: str, source_sha256: str, project_manifest_sha256: str,
        toolchain_manifest_sha256: str, pairs: Iterable[tuple[ReplayReceipt,ReplayRequest]],
        trusted_keys: Mapping[str,bytes]) -> IndependentReplayReport:
    if problem_id not in OPEN_PROBLEM_IDS: raise ValueError("not an open Millennium problem")
    _required(statement_id,"statement_id")
    for k,v in (("statement_sha256",statement_sha256),("source_sha256",source_sha256),("project_manifest_sha256",project_manifest_sha256),("toolchain_manifest_sha256",toolchain_manifest_sha256)): _sha(v,k)
    rows=tuple(pairs); requests=[]; assessments=[]
    for receipt,request in rows:
        request.validate()
        if (request.problem_id,request.statement_id,request.statement_version,request.statement_sha256,request.source_sha256,request.project_manifest_sha256,request.toolchain_manifest_sha256)!=(problem_id,statement_id,statement_version,statement_sha256,source_sha256,project_manifest_sha256,toolchain_manifest_sha256): raise ValueError("request differs from exact statement/artifact binding")
        requests.append(request); assessments.append(assess_replay(receipt,expected=request,trusted_keys=trusted_keys))
    if len({x.replay_id for x in requests})!=len(rows): raise ValueError("duplicate replay IDs")
    if len({x.nonce for x in requests})!=len(rows): raise ValueError("replayed nonce")
    runners={x.runner_id for x in requests}; orgs={x.organization for x in requests}; envs={x.environment_id for x in requests}
    ready=len(rows)>=2 and len(runners)>=2 and len(orgs)>=2 and len(envs)>=2 and all(x.authenticated and x.execution_accepted and x.exact_binding for x in assessments)
    decision="SIGNED_REPLAY_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_KERNEL_AND_PROOF_REVIEW" if ready else "INDEPENDENT_KERNEL_REPLAY_INCOMPLETE"
    payload=dict(problem_id=problem_id,statement_id=statement_id,statement_version=statement_version,statement_sha256=statement_sha256,source_sha256=source_sha256,project_manifest_sha256=project_manifest_sha256,toolchain_manifest_sha256=toolchain_manifest_sha256,assessments=[asdict(x) for x in assessments],runner_count=len(runners),organization_count=len(orgs),environment_count=len(envs),decision=decision,proof_validity="NOT_VERIFIED",theorem_resolution="NOT_ASSESSED",claim_state_mutated=False)
    report=IndependentReplayReport(problem_id,statement_id,statement_version,statement_sha256,source_sha256,project_manifest_sha256,toolchain_manifest_sha256,tuple(assessments),len(runners),len(orgs),len(envs),decision,_digest(payload))
    validate_replay_report(report)
    return report

def validate_replay_report(report):
    if not isinstance(report,IndependentReplayReport): raise ValueError("IndependentReplayReport required")
    if report.problem_id not in OPEN_PROBLEM_IDS: raise ValueError("invalid problem")
    if (report.proof_validity,report.theorem_resolution,report.claim_state_mutated)!=("NOT_VERIFIED","NOT_ASSESSED",False): raise ValueError("proof state promotion is forbidden")
    payload={k:v for k,v in asdict(report).items() if k!="report_sha256"}
    if _digest(payload)!=report.report_sha256: raise ValueError("report digest mismatch")
    return True
