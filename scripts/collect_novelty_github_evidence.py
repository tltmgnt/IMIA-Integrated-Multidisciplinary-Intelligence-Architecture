#!/usr/bin/env python3
"""Collect PR and check-run metadata bound to exact GitHub commit SHAs."""
from __future__ import annotations
import argparse, json, os, re, urllib.error, urllib.request
from pathlib import Path
from typing import Any, Callable
HEADING=re.compile(r"^###\\s+(N-\\d{3})\\s+—\\s+(.+?)\\s*$",re.MULTILINE)
PR_REF=re.compile(r"\\bPR\\s+#(\\d+)\\b",re.IGNORECASE)
INLINE=re.compile(r"\\x60([^\\x60]+)\\x60")

def parse_clusters(text:str)->list[dict[str,Any]]:
    ms=list(HEADING.finditer(text)); out=[]
    for i,m in enumerate(ms):
        section=text[m.start():ms[i+1].start() if i+1<len(ms) else len(text)]
        ev=re.search(r"^\\*\\*Evidence:\\*\\*\\s*(.*)$",section,re.MULTILINE)
        paths=[]
        if ev:
            for raw in INLINE.findall(ev.group(1)):
                p=raw.strip().rstrip(".,;:")
                if p and "/" in p and "://" not in p: paths.append(p)
        out.append({"id":m.group(1),"title":m.group(2),
                    "pr_numbers":sorted({int(x) for x in PR_REF.findall(section)}),
                    "cited_paths":list(dict.fromkeys(paths))})
    return out

def _get_json(url:str,token:str)->dict[str,Any]:
    req=urllib.request.Request(url,headers={"Accept":"application/vnd.github+json",
      "Authorization":f"Bearer {token}","X-GitHub-Api-Version":"2022-11-28",
      "User-Agent":"IMIA-novelty-evidence-mapper"})
    with urllib.request.urlopen(req,timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def _checks(repo:str,sha:str|None,token:str,get:Callable)->dict[str,Any]:
    if not sha: return {"tested_sha":None,"state":"UNAVAILABLE","check_count":0,"checks":[]}
    data=get(f"https://api.github.com/repos/{repo}/commits/{sha}/check-runs",token)
    rows=[{"name":c.get("name"),"status":c.get("status"),
           "conclusion":c.get("conclusion"),"details_url":c.get("html_url")}
          for c in data.get("check_runs",[])]
    if not rows: state="NO_CHECK_RUNS_REPORTED"
    elif any(c["status"]!="completed" for c in rows): state="PENDING"
    elif any(c["conclusion"] not in ("success","neutral","skipped") for c in rows): state="FAILURE"
    else: state="SUCCESS"
    return {"tested_sha":sha,"state":state,"check_count":len(rows),"checks":rows}

def collect(repo:str,register_text:str,token:str,get:Callable=_get_json)->dict[str,Any]:
    clusters=[]
    for cluster in parse_clusters(register_text):
        prs=[]
        for number in cluster["pr_numbers"]:
            try:
                pr=get(f"https://api.github.com/repos/{repo}/pulls/{number}",token)
                head=pr.get("head",{}).get("sha"); merged=bool(pr.get("merged_at"))
                merge=pr.get("merge_commit_sha")
                prs.append({"number":number,"state":pr.get("state"),"merged":merged,
                  "head_sha":head,"merge_commit_sha":merge,
                  "head_checks":_checks(repo,head,token,get),
                  "merge_checks":_checks(repo,merge,token,get) if merged else None,
                  "metadata_state":"AVAILABLE"})
            except (urllib.error.URLError,TimeoutError,ValueError,KeyError) as exc:
                prs.append({"number":number,"metadata_state":"UNAVAILABLE",
                            "error_type":type(exc).__name__})
        clusters.append({**cluster,"pull_requests":prs})
    return {"schema_version":"1.0.0","record_type":"imia_novelty_github_evidence",
      "repository":repo,"clusters":clusters,
      "assurance_limits":["PR metadata and checks are bound to exact GitHub SHAs.",
       "A successful check run is software evidence, not scientific proof.",
       "PR head SHA and merge commit SHA are distinct and never conflated.",
       "No PR reference means no GitHub metadata was collected.",
       "Prior-art novelty, patentability, and semantic claim fidelity are not assessed."]}

def main()->int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True)
    p.add_argument("--register",type=Path,default=Path("docs/IMIA_NOVELTY_REGISTER.md"))
    p.add_argument("--output",type=Path,default=Path("artifacts/novelty-github-evidence.json"))
    a=p.parse_args(); token=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token: p.error("set GITHUB_TOKEN or GH_TOKEN; token is never written to output")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",a.repo): p.error("--repo must be owner/name")
    if not a.register.is_file(): p.error(f"register not found: {a.register}")
    report=collect(a.repo,a.register.read_text(encoding="utf-8"),token)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\\n",encoding="utf-8")
    print(f"Collected GitHub evidence for {len(report['clusters'])} novelty clusters -> {a.output}")
    return 0
if __name__=="__main__": raise SystemExit(main())
