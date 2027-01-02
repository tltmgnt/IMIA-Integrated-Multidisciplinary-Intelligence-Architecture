#!/usr/bin/env python3
"""Read-only, fail-closed PR reconnaissance and validation controller."""
import argparse, json, subprocess, sys
from dataclasses import asdict, dataclass
from enum import Enum

class Decision(str, Enum):
    ACCEPT="ACCEPT"; REJECT="REJECT"; REVALIDATE="REVALIDATE"
    ESCALATE="ESCALATE"; BLOCKED="BLOCKED"; INCONCLUSIVE="INCONCLUSIVE"

@dataclass(frozen=True)
class Check:
    name: str
    status: str
    conclusion: str | None
    head_sha: str

@dataclass(frozen=True)
class MissionReport:
    repository: str
    pr_number: int
    base_sha: str
    head_sha: str
    decision: str
    checks: tuple[Check, ...]
    reasons: tuple[str, ...]
    next_actions: tuple[str, ...]

def gh_json(endpoint):
    p=subprocess.run(["gh","api",endpoint],capture_output=True,text=True,timeout=60)
    if p.returncode: raise RuntimeError(p.stderr.strip() or "GitHub API read failed")
    return json.loads(p.stdout)

def classify(pr, checks):
    head=pr["head"]["sha"]
    if pr.get("state")!="open" or pr.get("merged"):
        return Decision.BLOCKED, ["PR is not open or is already merged."]
    if not checks: return Decision.INCONCLUSIVE, ["No check runs attached to current head."]
    stale=[c.name for c in checks if c.head_sha!=head]
    if stale: return Decision.REVALIDATE, ["Stale evidence: "+", ".join(stale)]
    failed=[c.name for c in checks if c.conclusion=="failure"]
    if failed: return Decision.REJECT, ["Failed checks: "+", ".join(failed)]
    pending=[c.name for c in checks if c.status!="completed"]
    if pending: return Decision.INCONCLUSIVE, ["Pending checks: "+", ".join(pending)]
    other=[c.name for c in checks if c.conclusion not in ("success","neutral","skipped")]
    if other: return Decision.BLOCKED, ["Unaccepted check conclusions: "+", ".join(other)]
    return Decision.ACCEPT, ["All observed checks succeeded on the current head."]

def inspect(repo, number):
    pr=gh_json(f"repos/{repo}/pulls/{number}")
    head=pr["head"]["sha"]
    raw=gh_json(f"repos/{repo}/commits/{head}/check-runs")
    checks=tuple(Check(x.get("name","unnamed"),x.get("status","unknown"),
                       x.get("conclusion"),x.get("head_sha",""))
                 for x in raw.get("check_runs",[]))
    decision,reasons=classify(pr,list(checks))
    actions={
      Decision.ACCEPT:["Obtain independent review; confirm required-check policy.","Require human authorization before merge."],
      Decision.REJECT:["Fetch failed job logs.","Record competing causal hypotheses and discriminating tests.","Propose minimal repair plus regression test."],
      Decision.REVALIDATE:["Invalidate stale evidence.","Rerun required checks on current head."],
      Decision.INCONCLUSIVE:["Wait for pending checks or investigate missing coverage."],
      Decision.BLOCKED:["Resolve PR state or policy blockers; do not write or merge."],
      Decision.ESCALATE:["Escalate unresolved critical uncertainty to a human."]
    }[decision]
    return MissionReport(repo,number,pr["base"]["sha"],head,decision.value,checks,tuple(reasons),tuple(actions))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repository"); ap.add_argument("pr",type=int); ap.add_argument("--output")
    a=ap.parse_args()
    try: report=inspect(a.repository,a.pr)
    except (KeyError,ValueError,RuntimeError,subprocess.TimeoutExpired) as e:
        print("BLOCKED: "+str(e),file=sys.stderr); return 2
    payload=json.dumps(asdict(report),indent=2)
    if a.output:
        with open(a.output,"w",encoding="utf-8") as f: f.write(payload+"\\n")
    print(payload)
    return 0 if report.decision==Decision.ACCEPT.value else 1

if __name__=="__main__": raise SystemExit(main())
