#!/usr/bin/env python3
"""Adversarial negative-corpus differential validation for bounded text DRAT."""
from __future__ import annotations
import argparse, base64, hashlib, json, pathlib, subprocess, tempfile
from datetime import datetime, timezone

REFERENCE_COMMIT = "2e3b2dc0ecf938addbd779d42877b6ed69d9a985"
VALID_CNF = b"p cnf 2 4\n1 2 0\n-1 2 0\n1 -2 0\n-1 -2 0\n"
VALID_PROOF = b"2 0\n-2 0\n0\n"

def corpus() -> list[dict]:
    sat_cnf = b"p cnf 2 1\n1 2 0\n"
    unit_cnf = b"p cnf 1 1\n1 0\n"
    return [
        {"name":"valid_control","cnf":VALID_CNF,"proof":VALID_PROOF,"expected":"accepted"},
        {"name":"satisfiable_formula_empty_clause","cnf":sat_cnf,"proof":b"0\n","expected":"rejected"},
        {"name":"satisfiable_unit_formula_false_unit","cnf":unit_cnf,"proof":b"-1 0\n0\n","expected":"rejected"},
        {"name":"invalid_addition_on_satisfiable_source","cnf":unit_cnf,"proof":b"-1 0\n","expected":"rejected"},
        {"name":"proof_literal_out_of_range","cnf":sat_cnf,"proof":b"3 0\n0\n","expected":"rejected"},
        {"name":"proof_missing_terminator","cnf":sat_cnf,"proof":b"not-a-literal 0\n","expected":"rejected"},
        {"name":"proof_non_integer_token","cnf":sat_cnf,"proof":b"not-a-literal 0\n0\n","expected":"rejected"},
        {"name":"cnf_corrupted_to_satisfiable","cnf":b"p cnf 2 3\n1 2 0\n-1 2 0\n1 -2 0\n","proof":VALID_PROOF,"expected":"rejected"},
        {"name":"proof_truncated_mid_record","cnf":sat_cnf,"proof":b"3 0\n-2 x\n","expected":"rejected"},
    ]

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def run_checker(command: list[str], cnf: pathlib.Path, proof: pathlib.Path, reference: bool=False) -> dict:
    argv = command + [str(cnf), str(proof)] + (["-f"] if reference else [])
    try:
        result = subprocess.run(argv,capture_output=True,text=True,check=False,timeout=10)
    except subprocess.TimeoutExpired:
        return {"verdict":"inconclusive","exit_code":None,"error":"timeout"}
    output = result.stdout + "\n" + result.stderr
    if reference:
        if "s VERIFIED" in output: verdict = "accepted"
        elif "s NOT VERIFIED" in output or "s DERIVATION" in output or result.returncode != 0:
            verdict = "rejected"
        else: verdict = "inconclusive"
    else:
        verdict = "accepted" if result.returncode == 0 else "rejected"
    return {"verdict":verdict,"exit_code":result.returncode,
            "stdout_tail":result.stdout[-1200:],"stderr_tail":result.stderr[-1200:]}

def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--reference",required=True,type=pathlib.Path)
    parser.add_argument("--reference-repo",required=True,type=pathlib.Path)
    parser.add_argument("--cpp",required=True,type=pathlib.Path)
    parser.add_argument("--rust",required=True,type=pathlib.Path)
    parser.add_argument("--evidence",required=True,type=pathlib.Path)
    args=parser.parse_args()
    reference,repo=args.reference.resolve(),args.reference_repo.resolve()
    cpp,rust=args.cpp.resolve(),args.rust.resolve()
    for binary in (reference,cpp,rust):
        if not binary.is_file(): raise SystemExit(f"required checker not found: {binary}")
    checkout=subprocess.run(["git","-C",str(repo),"rev-parse","HEAD"],capture_output=True,text=True,check=True).stdout.strip()
    if checkout != REFERENCE_COMMIT: raise SystemExit(f"pinned DRAT-trim mismatch: {checkout}")
    cases=[]
    with tempfile.TemporaryDirectory(prefix="imia-e24-adversarial-") as tmp:
        root=pathlib.Path(tmp)
        for index,item in enumerate(corpus()):
            cnf,proof=root/f"case-{index:02d}.cnf",root/f"case-{index:02d}.drat"
            cnf.write_bytes(item["cnf"]); proof.write_bytes(item["proof"])
            results={
                "rust":run_checker([str(rust),"verify-drat"],cnf,proof),
                "cpp17":run_checker([str(cpp)],cnf,proof),
                "drat_trim":run_checker([str(reference)],cnf,proof,reference=True),
            }
            verdicts={name:value["verdict"] for name,value in results.items()}
            expected=item["expected"]
            cases.append({"name":item["name"],"expected_verdict":expected,
                "passed":all(v==expected for v in verdicts.values()),
                "cnf_sha256":sha256(item["cnf"]),"proof_sha256":sha256(item["proof"]),
                "cnf_base64":base64.b64encode(item["cnf"]).decode("ascii"),
                "proof_base64":base64.b64encode(item["proof"]).decode("ascii"),
                "cnf_bytes":len(item["cnf"]),"proof_bytes":len(item["proof"]),
                "verdicts":verdicts,"results":results})
    failures=[{"case":c["name"],"expected":c["expected_verdict"],"verdicts":c["verdicts"]} for c in cases if not c["passed"]]
    evidence={"schema":"imia-e24-adversarial-proof-validation-v1",
        "created_at_utc":datetime.now(timezone.utc).isoformat(),"reference_commit":checkout,
        "case_count":len(cases),"positive_control_count":sum(c["expected_verdict"]=="accepted" for c in cases),
        "negative_case_count":sum(c["expected_verdict"]=="rejected" for c in cases),
        "failure_count":len(failures),"failures":failures,"cases":cases,
        "assurance_boundary":"Finite adversarial corpus for the declared bounded text-DRAT profile; not exhaustive parser fuzzing, checker correctness proof, unrestricted DRAT compatibility, formal verification, or a P-versus-NP result."}
    args.evidence.parent.mkdir(parents=True,exist_ok=True)
    args.evidence.write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(f"E24 adversarial proof validation: {len(cases)} cases; {len(failures)} failures")
    for failure in failures:
        print("FAIL:", json.dumps(failure, sort_keys=True))
    return 1 if failures else 0

if __name__=="__main__":
    raise SystemExit(main())
