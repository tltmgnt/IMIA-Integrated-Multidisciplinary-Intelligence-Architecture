#!/usr/bin/env python3
"""Strict E17/E18 evidence validation with adversarial mutation self-tests."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import pathlib
import re
import sys
import tempfile

REFERENCE_COMMIT = "2e3b2dc0ecf938addbd779d42877b6ed69d9a985"
CHECKERS = ("rust", "cpp17", "drat_trim")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
E18_EXPECTED_CASES = ["single-line-empty","leading-and-trailing-whitespace","comment-and-blank-lines","multiline-rup-record","multiple-records-one-line","crlf-records","valid-trailing-record-after-empty","malformed-trailing-data-after-empty","truncated-trailing-record-after-empty","present-clause-deletion","absent-clause-deletion","unit-clause-deletion-is-ignored","duplicate-nonunit-deletion-removes-one","reject-satisfiable-empty","reject-nonredundant-addition","reject-truncated-proof"]


def validate(e17: dict, e18: dict) -> list[str]:
    errors: list[str] = []
    if e17.get("schema") != "imia-drat-three-way-differential-v3":
        errors.append("E17 schema mismatch")
    if e18.get("schema") != "imia-drat-profile-conformance-v1":
        errors.append("E18 schema mismatch")
    if e17.get("reference", {}).get("commit") != REFERENCE_COMMIT:
        errors.append("E17 declared reference commit mismatch")
    if e17.get("reference", {}).get("verified_checkout_head") != REFERENCE_COMMIT:
        errors.append("E17 verified reference checkout mismatch")
    for field in ("reference_commit", "verified_reference_checkout_head"):
        if e18.get(field) != REFERENCE_COMMIT:
            errors.append(f"E18 {field} mismatch")

    e17_cases = e17.get("cases")
    if not isinstance(e17_cases, list) or len(e17_cases) != 8:
        errors.append("E17 must contain exactly 8 cases")
        e17_cases = e17_cases if isinstance(e17_cases, list) else []
    if e17.get("failures") not in (None, []):
        errors.append("E17 reports failures")
    seen: set[str] = set()
    for case in e17_cases:
        name = case.get("name") if isinstance(case, dict) else None
        if not isinstance(name, str) or not name:
            errors.append("E17 case has missing/invalid name")
            continue
        if name in seen:
            errors.append(f"E17 duplicate case: {name}")
        seen.add(name)
        expected = case.get("expected_verdict")
        expected_by_checker = case.get("expected_verdicts_by_checker")
        results = case.get("results")
        allowed = {"accepted", "rejected", "inconclusive"}
        if not isinstance(results, dict):
            errors.append(f"E17 checker results invalid: {name}")
            continue
        if (not isinstance(expected_by_checker, dict)
                or set(expected_by_checker) != set(CHECKERS)
                or any(value not in allowed for value in expected_by_checker.values())):
            errors.append(f"E17 per-checker expected verdict map invalid: {name}")
            continue
        actual = {
            checker: (results.get(checker, {}).get("verdict")
                      if isinstance(results.get(checker), dict) else None)
            for checker in CHECKERS
        }
        if any(value not in allowed for value in actual.values()):
            errors.append(f"E17 actual checker verdict invalid: {name}")
        expected_agreement = len(set(expected_by_checker.values())) == 1
        actual_agreement = len(set(actual.values())) == 1
        expected_classification = (
            "shared_profile_expectation" if expected_agreement
            else "documented_profile_divergence"
        )
        if case.get("comparison_classification") != expected_classification:
            errors.append(f"E17 comparison classification mismatch: {name}")
        if case.get("three_way_agreement") is not actual_agreement:
            errors.append(f"E17 three-way agreement flag mismatch: {name}")
        common_expected = next(iter(expected_by_checker.values())) if expected_agreement else None
        if expected != common_expected:
            errors.append(f"E17 common expected verdict mismatch: {name}")
        expected_match = all(actual[key] == expected_by_checker[key] for key in CHECKERS)
        if case.get("expected_verdict_match") is not expected_match or not expected_match:
            errors.append(f"E17 per-checker expected verdict mismatch: {name}")

    e18_cases = e18.get("cases")
    if not isinstance(e18_cases, list) or len(e18_cases) != len(E18_EXPECTED_CASES):
        errors.append(f"E18 must contain exactly {len(E18_EXPECTED_CASES)} profile cases")
        e18_cases = e18_cases if isinstance(e18_cases, list) else []
    if e18.get("case_count") != len(E18_EXPECTED_CASES):
        errors.append(f"E18 case_count must equal {len(E18_EXPECTED_CASES)}")
    actual_names = [case.get("name") for case in e18_cases if isinstance(case, dict)]
    if actual_names != E18_EXPECTED_CASES:
        errors.append("E18 case names/order do not match the pinned profile corpus")
    if e18.get("failure_count") != 0:
        errors.append("E18 failure_count must equal zero")
    seen.clear()
    for case in e18_cases:
        name = case.get("name") if isinstance(case, dict) else None
        if not isinstance(name, str) or not name:
            errors.append("E18 case has missing/invalid name")
            continue
        if name in seen:
            errors.append(f"E18 duplicate case: {name}")
        seen.add(name)
        expected = case.get("expected_accept")
        expected_verdicts = case.get("expected_verdicts")
        verdicts = case.get("verdicts")
        if type(expected) is not bool or not isinstance(verdicts, dict):
            errors.append(f"E18 expected verdict/verdict map invalid: {name}")
            continue
        # Most profile cases expect three-way agreement. A small number of
        # explicitly documented parser-boundary cases intentionally preserve
        # checker-specific outcomes; validate those against their own contract
        # rather than collapsing them into expected_accept.
        if expected_verdicts is None:
            expected_verdicts = {checker: expected for checker in CHECKERS}
        if not isinstance(expected_verdicts, dict) or set(expected_verdicts) != set(CHECKERS):
            errors.append(f"E18 expected_verdicts map invalid: {name}")
            continue
        if any(type(expected_verdicts.get(k)) is not bool for k in CHECKERS):
            errors.append(f"E18 expected_verdicts values invalid: {name}")
            continue
        if any(type(verdicts.get(k)) is not bool or verdicts.get(k) is not expected_verdicts[k]
               for k in CHECKERS):
            errors.append(f"E18 checker verdict mismatch: {name}")
    errors.extend(validate_r25_probes(e18))
    return errors



R25_EXPECTED_PROBES = [
    "r25-duplicate-source-delete-once",
    "r25-duplicate-source-delete-twice",
    "r25-duplicate-source-delete-three-times",
    "r25-unit-source-delete",
]


def validate_r25_probes(e18: dict) -> list[str]:
    """Validate observational R25 evidence bytes and bind hashes to source fixtures."""
    from profile_conformance import parse_reference_verdict, r25_probe_fixtures

    errors: list[str] = []
    expected = {
        name: (hashlib.sha256(cnf).hexdigest(), hashlib.sha256(proof).hexdigest())
        for name, cnf, proof in r25_probe_fixtures()
    }
    probes = e18.get("r25_deletion_probes")
    if not isinstance(probes, list) or len(probes) != len(R25_EXPECTED_PROBES):
        errors.append(f"R25 must contain exactly {len(R25_EXPECTED_PROBES)} observational probes")
        return errors
    if e18.get("r25_deletion_probe_count") != len(R25_EXPECTED_PROBES):
        errors.append("R25 deletion probe count mismatch")

    for index, probe in enumerate(probes):
        if not isinstance(probe, dict):
            errors.append(f"R25 probe {index} is not an object")
            continue
        name = R25_EXPECTED_PROBES[index]
        if probe.get("name") != name:
            errors.append(f"R25 probe order/name mismatch at {index}")
            continue
        if probe.get("adjudication_status") != "PENDING_REVIEW_NO_EXPECTED_VERDICT":
            errors.append(f"R25 adjudication status must remain pending: {name}")
        if "expected_verdict" in probe or "expected_verdicts" in probe:
            errors.append(f"R25 observational probe must not encode an expected verdict: {name}")
        if (probe.get("formula_sha256"), probe.get("proof_sha256")) != expected[name]:
            errors.append(f"R25 input hashes are not bound to committed fixtures: {name}")
        for field in ("formula_sha256", "proof_sha256"):
            if not isinstance(probe.get(field), str) or not HEX64.fullmatch(probe[field]):
                errors.append(f"R25 {field} is malformed: {name}")
        if probe.get("checker_modes") != {
            "drat_trim": ["-f"],
            "cpp17": ["default"],
            "rust": ["verify-drat", "default"],
        }:
            errors.append(f"R25 checker mode metadata mismatch: {name}")
        scope = probe.get("comparison_scope")
        if not isinstance(scope, str) or "observational only" not in scope:
            errors.append(f"R25 comparison scope is not explicitly observational: {name}")

        observed, results = probe.get("observed_verdicts"), probe.get("checker_results")
        if not isinstance(observed, dict) or not isinstance(results, dict):
            errors.append(f"R25 observed verdicts/checker results missing: {name}")
            continue
        expected_keys = {"drat_trim_forward_unsat", "cpp17", "rust"}
        if set(observed) != expected_keys or set(results) != expected_keys:
            errors.append(f"R25 checker evidence keys mismatch: {name}")
            continue

        decoded: dict[str, dict[str, bytes]] = {}
        for checker in expected_keys:
            record = results.get(checker)
            if not isinstance(record, dict) or type(record.get("exit_code")) is not int:
                errors.append(f"R25 checker evidence/exit code invalid: {name}/{checker}")
                continue
            streams: dict[str, bytes] = {}
            for stream in ("stdout", "stderr"):
                try:
                    raw = base64.b64decode(record.get(f"{stream}_base64"), validate=True)
                except (ValueError, TypeError):
                    errors.append(f"R25 {stream} base64 invalid: {name}/{checker}")
                    continue
                digest = record.get(f"{stream}_sha256")
                if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                    errors.append(f"R25 {stream} SHA-256 malformed: {name}/{checker}")
                elif hashlib.sha256(raw).hexdigest() != digest:
                    errors.append(f"R25 {stream} bytes/hash mismatch: {name}/{checker}")
                preview = raw[-4000:].decode("utf-8", errors="replace")
                if record.get(stream) != preview:
                    errors.append(f"R25 {stream} preview mismatch: {name}/{checker}")
                streams[stream] = raw
            decoded[checker] = streams

        ref_streams = decoded.get("drat_trim_forward_unsat", {})
        if set(ref_streams) == {"stdout", "stderr"}:
            actual = parse_reference_verdict(ref_streams["stdout"] + ref_streams["stderr"])
            if observed.get("drat_trim_forward_unsat") is not actual:
                errors.append(f"R25 reference verdict differs from retained raw bytes: {name}")
        for checker in ("cpp17", "rust"):
            record = results.get(checker)
            if isinstance(record, dict) and type(record.get("exit_code")) is int:
                if observed.get(checker) is not (record["exit_code"] == 0):
                    errors.append(f"R25 {checker} verdict differs from exit code: {name}")
    return errors

def validate_e23(e23: dict) -> list[str]:
    errors: list[str] = []
    if e23.get("schema") != "imia-e23-drat-metamorphic-invariance-v1":
        errors.append("E23 schema mismatch")
    if e23.get("reference_commit") != REFERENCE_COMMIT:
        errors.append("E23 pinned reference commit mismatch")
    if e23.get("seed") != 20261229:
        errors.append("E23 default seed mismatch")
    cases = e23.get("cases")
    if not isinstance(cases, list) or len(cases) != 128:
        errors.append("E23 must contain exactly 128 cases")
        cases = cases if isinstance(cases, list) else []
    if e23.get("case_count") != 128:
        errors.append("E23 case_count must equal 128")
    if e23.get("failure_count") != 0 or e23.get("failures") != []:
        errors.append("E23 reports failures or nonzero failure_count")
    divergences = e23.get("known_profile_divergences")
    if not isinstance(divergences, list) or len(divergences) != 1:
        errors.append("E23 must preserve exactly one known reference-profile divergence")
    else:
        divergence = divergences[0]
        expected = {"rust": "accepted", "cpp17": "accepted", "drat_trim": "rejected"}
        if divergence.get("id") != "E23-DIV-01" or divergence.get("classification") != "KNOWN_REFERENCE_PROFILE_LIMITATION":
            errors.append("E23 known divergence identity/classification mismatch")
        if divergence.get("expected_verdicts") != expected or divergence.get("verdicts") != expected:
            errors.append("E23 known tab-separator divergence changed or was not reproduced")
        if divergence.get("passed") is not True:
            errors.append("E23 known divergence did not match its expected disposition")
        for field in ("cnf_sha256", "proof_sha256"):
            if not isinstance(divergence.get(field), str) or not HEX64.fullmatch(divergence[field]):
                errors.append(f"E23 known divergence {field} invalid")
    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            errors.append(f"E23 case {index} is not an object")
            continue
        name = case.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"E23 case {index} has invalid name")
            continue
        if name in seen:
            errors.append(f"E23 duplicate case: {name}")
        seen.add(name)
        if name != f"metamorphic-{index:04d}":
            errors.append(f"E23 case order/name mismatch: {name}")
        for field in ("cnf_sha256", "proof_sha256"):
            if not isinstance(case.get(field), str) or not HEX64.fullmatch(case[field]):
                errors.append(f"E23 {field} invalid: {name}")
        if case.get("expected_verdict") != "accepted" or case.get("passed") is not True:
            errors.append(f"E23 expected acceptance missing/false: {name}")
        verdicts = case.get("verdicts")
        if not isinstance(verdicts, dict) or any(verdicts.get(k) != "accepted" for k in CHECKERS):
            errors.append(f"E23 three-way acceptance mismatch: {name}")
        results = case.get("results")
        if not isinstance(results, dict) or any(
            not isinstance(results.get(k), dict) or results[k].get("verdict") != "accepted"
            for k in CHECKERS
        ):
            errors.append(f"E23 detailed checker results missing/mismatch: {name}")
        permutation = case.get("variable_permutation")
        signs = case.get("sign_flips")
        if not isinstance(permutation, list) or sorted(permutation) != [1, 2]:
            errors.append(f"E23 variable permutation invalid: {name}")
        if not isinstance(signs, dict) or set(signs) != {"1", "2"} or any(
            type(signs.get(k)) is not int or signs[k] not in (-1, 1) for k in ("1", "2")
        ):
            errors.append(f"E23 sign-flip map invalid: {name}")
    return errors



def validate_e24(e24: dict) -> list[str]:
    errors: list[str] = []
    if e24.get("schema") != "imia-e24-adversarial-proof-validation-v1":
        errors.append("E24 schema mismatch")
    if e24.get("reference_commit") != REFERENCE_COMMIT:
        errors.append("E24 pinned reference commit mismatch")
    cases = e24.get("cases")
    if not isinstance(cases, list) or len(cases) != 9:
        errors.append("E24 must contain exactly 9 cases")
        cases = cases if isinstance(cases, list) else []
    if e24.get("case_count") != 9:
        errors.append("E24 case_count must equal 9")
    if e24.get("positive_control_count") != 1 or e24.get("negative_case_count") != 8:
        errors.append("E24 positive/negative case counts mismatch")
    if e24.get("failure_count") != 0 or e24.get("failures") != []:
        errors.append("E24 reports failures or nonzero failure_count")
    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            errors.append(f"E24 case {index} is not an object")
            continue
        name = case.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"E24 case {index} has invalid name")
            continue
        if name in seen:
            errors.append(f"E24 duplicate case: {name}")
        seen.add(name)
        expected = "accepted" if name == "valid_control" else "rejected"
        if case.get("expected_verdict") != expected or case.get("passed") is not True:
            errors.append(f"E24 expected verdict/pass mismatch: {name}")
        for field in ("cnf_sha256", "proof_sha256"):
            digest = case.get(field)
            if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                errors.append(f"E24 {field} invalid: {name}")
        if type(case.get("cnf_bytes")) is not int or case["cnf_bytes"] < 0:
            errors.append(f"E24 CNF byte count invalid: {name}")
        if type(case.get("proof_bytes")) is not int or case["proof_bytes"] < 0:
            errors.append(f"E24 proof byte count invalid: {name}")
        try:
            cnf_bytes = base64.b64decode(case.get("cnf_base64", ""), validate=True)
            proof_bytes = base64.b64decode(case.get("proof_base64", ""), validate=True)
            if len(cnf_bytes) != case.get("cnf_bytes") or hashlib.sha256(cnf_bytes).hexdigest() != case.get("cnf_sha256"):
                errors.append(f"E24 CNF embedded bytes/hash mismatch: {name}")
            if len(proof_bytes) != case.get("proof_bytes") or hashlib.sha256(proof_bytes).hexdigest() != case.get("proof_sha256"):
                errors.append(f"E24 proof embedded bytes/hash mismatch: {name}")
        except (ValueError, TypeError):
            errors.append(f"E24 embedded input encoding invalid: {name}")
        verdicts = case.get("verdicts")
        results = case.get("results")
        if not isinstance(verdicts, dict) or not isinstance(results, dict):
            errors.append(f"E24 verdict/results missing: {name}")
            continue
        for checker in CHECKERS:
            if verdicts.get(checker) != expected:
                errors.append(f"E24 {checker} verdict mismatch: {name}")
            if not isinstance(results.get(checker), dict) or results[checker].get("verdict") != expected:
                errors.append(f"E24 {checker} detailed result mismatch: {name}")
    return errors


def validate_e22(e22: dict) -> list[str]:
    """Validate E22 against the deterministic corpus generator, not self-declared hashes."""
    import random
    from differential_fuzz import make_case

    errors: list[str] = []
    if e22.get("schema") != "imia-e22-seeded-drat-differential-fuzz-v1":
        errors.append("E22 schema mismatch")
    if e22.get("reference_commit") != REFERENCE_COMMIT:
        errors.append("E22 pinned reference commit mismatch")
    seed, cases_per_family = e22.get("seed"), e22.get("cases_per_family")
    if seed != 20261228 or cases_per_family != 32:
        errors.append("E22 seed or cases-per-family mismatch")
    families = [
        "valid-empty", "valid-trailing-record", "reject-incomplete",
        "reject-non-rup", "reject-out-of-range", "reject-malformed",
    ]
    if e22.get("families") != families:
        errors.append("E22 family declaration mismatch")
    cases = e22.get("cases")
    if not isinstance(cases, list) or len(cases) != 192:
        errors.append("E22 must contain exactly 192 cases")
        cases = cases if isinstance(cases, list) else []
    if e22.get("case_count") != 192 or e22.get("failure_count") != 0 or e22.get("failures") != []:
        errors.append("E22 case/failure counts or failure list mismatch")

    rng = random.Random(seed if type(seed) is int else 20261228)
    expected_index = 0
    for family in families:
        for family_index in range(32):
            generated_cnf, generated_proof, generated_expected = make_case(
                rng, family, family_index
            )
            if expected_index >= len(cases):
                errors.append("E22 deterministic corpus is truncated")
                continue
            case = cases[expected_index]
            expected_index += 1
            name = f"{family}-{family_index:04d}"
            if not isinstance(case, dict):
                errors.append(f"E22 case {name} is not an object")
                continue
            if case.get("name") != name or case.get("family") != family or case.get("index") != family_index:
                errors.append(f"E22 deterministic case identity/order mismatch: {name}")
            if case.get("seed") != seed:
                errors.append(f"E22 seed binding mismatch: {name}")

            expected = case.get("expected_verdicts_by_checker")
            verdicts = case.get("verdicts")
            results = case.get("results")
            if expected != generated_expected:
                errors.append(f"E22 expectations do not match generated fixture: {name}")
            if not isinstance(expected, dict) or set(expected) != set(CHECKERS):
                errors.append(f"E22 per-checker expectations invalid: {name}")
                continue
            if not isinstance(verdicts, dict) or set(verdicts) != set(CHECKERS):
                errors.append(f"E22 checker verdict keys invalid: {name}")
                continue
            if not isinstance(results, dict) or set(results) != set(CHECKERS):
                errors.append(f"E22 checker result keys invalid: {name}")
                continue

            if case.get("cnf_sha256") != hashlib.sha256(generated_cnf).hexdigest():
                errors.append(f"E22 CNF digest is not bound to deterministic fixture: {name}")
            if case.get("proof_sha256") != hashlib.sha256(generated_proof).hexdigest():
                errors.append(f"E22 proof digest is not bound to deterministic fixture: {name}")

            for checker in CHECKERS:
                actual = verdicts.get(checker)
                detail = results.get(checker)
                if actual not in ("accepted", "rejected", "inconclusive"):
                    errors.append(f"E22 invalid {checker} verdict: {name}")
                if not isinstance(detail, dict) or detail.get("verdict") != actual:
                    errors.append(f"E22 {checker} detailed result mismatch: {name}")
                if actual != generated_expected[checker]:
                    errors.append(f"E22 {checker} differs from generated expectation: {name}")

            shared = len(set(generated_expected.values())) == 1
            classification = "shared_profile_expectation" if shared else "documented_profile_divergence"
            if case.get("comparison_classification") != classification:
                errors.append(f"E22 comparison classification mismatch: {name}")
            agreement = len(set(verdicts.values())) == 1
            if case.get("three_way_agreement") is not agreement or case.get("expected_verdict_match") is not True:
                errors.append(f"E22 agreement/expectation flags mismatch: {name}")
            common_expected = next(iter(generated_expected.values())) if shared else None
            if case.get("expected_verdict") != common_expected:
                errors.append(f"E22 shared expected verdict mismatch: {name}")

    if len(cases) != 192:
        errors.append("E22 case list length mismatch")
    return errors

def validate_manifest(path: pathlib.Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return ["SHA256SUMS manifest missing"]
    seen: set[str] = set()
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            digest, relative = raw.split("  ", 1)
        except ValueError:
            errors.append(f"manifest line {number} malformed")
            continue
        relative = relative.removeprefix("./")
        if relative in {".", ".."} or "/" in relative or "\\" in relative:
            errors.append(f"manifest line {number} has unsafe path: {relative}")
            continue
        if not HEX64.fullmatch(digest):
            errors.append(f"manifest line {number} has invalid SHA-256")
            continue
        if relative == "SHA256SUMS":
            errors.append("manifest must not contain a self-entry")
            continue
        if relative in seen:
            errors.append(f"manifest duplicate path: {relative}")
            continue
        seen.add(relative)
        target = path.parent / relative
        if not target.is_file():
            errors.append(f"manifest target missing: {relative}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            errors.append(f"manifest digest mismatch: {relative}")
    expected_files = {
        item.name for item in path.parent.iterdir()
        if item.is_file() and item.name != path.name
    }
    missing_entries = expected_files - seen
    if missing_entries:
        errors.append("manifest omits files: " + ", ".join(sorted(missing_entries)))
    extra_entries = seen - expected_files
    if extra_entries:
        errors.append("manifest contains unexpected paths: " + ", ".join(sorted(extra_entries)))
    if not seen:
        errors.append("manifest contains no evidence entries")
    return errors


def self_test() -> None:
    e17_cases = []
    for i in range(8):
        expected_by_checker = (
            {"rust": "rejected", "cpp17": "accepted", "drat_trim": "accepted"}
            if i == 4 else {checker: "accepted" for checker in CHECKERS}
        )
        e17_cases.append({
            "name": f"e17-{i}",
            "three_way_agreement": len(set(expected_by_checker.values())) == 1,
            "expected_verdict_match": True,
            "expected_verdict": (
                next(iter(expected_by_checker.values()))
                if len(set(expected_by_checker.values())) == 1 else None
            ),
            "expected_verdicts_by_checker": expected_by_checker,
            "comparison_classification": (
                "shared_profile_expectation"
                if len(set(expected_by_checker.values())) == 1
                else "documented_profile_divergence"
            ),
            "results": {
                checker: {"verdict": expected_by_checker[checker]}
                for checker in CHECKERS
            },
        })
    e17 = {"schema": "imia-drat-three-way-differential-v3",
           "reference": {"commit": REFERENCE_COMMIT, "verified_checkout_head": REFERENCE_COMMIT},
           "cases": e17_cases, "failures": []}
    e18 = {"schema": "imia-drat-profile-conformance-v1",
           "reference_commit": REFERENCE_COMMIT,
           "verified_reference_checkout_head": REFERENCE_COMMIT,
           "case_count": len(E18_EXPECTED_CASES), "failure_count": 0,
           "cases": [
               {
                   "name": name,
                   "expected_accept": (
                       {"drat_trim": True, "cpp17": False, "rust": False}
                       if name == "truncated-trailing-record-after-empty"
                       else name not in {
                           "malformed-trailing-data-after-empty",
                           "present-clause-deletion",
                           "reject-satisfiable-empty",
                           "reject-nonredundant-addition",
                           "reject-truncated-proof",
                       }
                   ),
                   "expected_verdicts": (
                       {"drat_trim": True, "cpp17": False, "rust": False}
                       if name == "truncated-trailing-record-after-empty"
                       else {k: name not in {
                           "malformed-trailing-data-after-empty",
                           "present-clause-deletion",
                           "reject-satisfiable-empty",
                           "reject-nonredundant-addition",
                           "reject-truncated-proof",
                       } for k in CHECKERS}
                   ),
                   "verdicts": (
                       {"drat_trim": True, "cpp17": False, "rust": False}
                       if name == "truncated-trailing-record-after-empty"
                       else {k: name not in {
                           "malformed-trailing-data-after-empty",
                           "present-clause-deletion",
                           "reject-satisfiable-empty",
                           "reject-nonredundant-addition",
                           "reject-truncated-proof",
                       } for k in CHECKERS}
                   ),
               }
               for i, name in enumerate(E18_EXPECTED_CASES)
           ]}
    from profile_conformance import r25_probe_fixtures
    e18["r25_deletion_probe_count"] = len(R25_EXPECTED_PROBES)
    e18["r25_deletion_probes"] = []
    for name, cnf, proof in r25_probe_fixtures():
        checker_evidence = {}
        for checker, stdout, exit_code in (
            ("drat_trim_forward_unsat", b"s VERIFIED\n", 0),
            ("cpp17", b"accepted\n", 0),
            ("rust", b"accepted\n", 0),
        ):
            stderr = b""
            checker_evidence[checker] = {
                "exit_code": exit_code,
                "stdout": stdout.decode(),
                "stderr": "",
                "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
                "stderr_sha256": hashlib.sha256(stderr).hexdigest(),
                "stdout_base64": base64.b64encode(stdout).decode("ascii"),
                "stderr_base64": base64.b64encode(stderr).decode("ascii"),
            }
        e18["r25_deletion_probes"].append({
            "name": name,
            "adjudication_status": "PENDING_REVIEW_NO_EXPECTED_VERDICT",
            "checker_modes": {
                "drat_trim": ["-f"],
                "cpp17": ["default"],
                "rust": ["verify-drat", "default"],
            },
            "comparison_scope": "observational only; modes are not asserted equivalent",
            "formula_sha256": hashlib.sha256(cnf).hexdigest(),
            "proof_sha256": hashlib.sha256(proof).hexdigest(),
            "observed_verdicts": {
                "drat_trim_forward_unsat": True,
                "cpp17": True,
                "rust": True,
            },
            "checker_results": checker_evidence,
        })
    assert validate(e17, e18) == [], "valid baseline fixture rejected"

    import copy
    import random
    from differential_fuzz import make_case
    e22_cases = []
    e22_families = [
        "valid-empty", "valid-trailing-record", "reject-incomplete",
        "reject-non-rup", "reject-out-of-range", "reject-malformed",
    ]
    rng = random.Random(20261228)
    for family in e22_families:
        for i in range(32):
            cnf_bytes, proof_bytes, expected = make_case(rng, family, i)
            verdicts = dict(expected)
            shared = len(set(expected.values())) == 1
            e22_cases.append({
                "name": f"{family}-{i:04d}", "family": family,
                "seed": 20261228, "index": i,
                "expected_verdict": next(iter(expected.values())) if shared else None,
                "expected_verdicts_by_checker": expected,
                "comparison_classification": "shared_profile_expectation" if shared else "documented_profile_divergence",
                "three_way_agreement": len(set(verdicts.values())) == 1,
                "expected_verdict_match": True,
                "cnf_sha256": hashlib.sha256(cnf_bytes).hexdigest(),
                "proof_sha256": hashlib.sha256(proof_bytes).hexdigest(),
                "verdicts": verdicts,
                "results": {checker: {"verdict": verdicts[checker]} for checker in CHECKERS},
            })
    e22 = {
        "schema": "imia-e22-seeded-drat-differential-fuzz-v1",
        "seed": 20261228, "cases_per_family": 32, "families": e22_families,
        "case_count": 192, "failure_count": 0, "failures": [],
        "reference_commit": REFERENCE_COMMIT, "cases": e22_cases,
    }
    assert validate_e22(e22) == [], "valid E22 baseline fixture rejected"
    bad_e22 = copy.deepcopy(e22)
    bad_e22["cases"][32]["verdicts"]["rust"] = "rejected"
    bad_e22["cases"][32]["results"]["rust"]["verdict"] = "rejected"
    assert validate_e22(bad_e22), "E22 per-checker expectation violation escaped detection"
    bad_e22 = copy.deepcopy(e22)
    bad_e22["cases"][32]["comparison_classification"] = "documented_profile_divergence"
    assert validate_e22(bad_e22), "E22 divergence misclassification escaped detection"
    bad_e22 = copy.deepcopy(e22)
    bad_e22["cases"][0]["proof_sha256"] = "b" * 64
    assert validate_e22(bad_e22), "E22 substituted proof digest escaped detection"
    bad_e22 = copy.deepcopy(e22)
    bad_e22["cases"][0]["family"] = "valid-trailing-record"
    assert validate_e22(bad_e22), "E22 family substitution escaped detection"

    e23 = {
        "schema": "imia-e23-drat-metamorphic-invariance-v1",
        "seed": 20261229, "case_count": 128, "failure_count": 0,
        "reference_commit": REFERENCE_COMMIT, "failures": [],
        "known_profile_divergences": [{
            "id": "E23-DIV-01", "classification": "KNOWN_REFERENCE_PROFILE_LIMITATION",
            "expected_verdicts": {"rust": "accepted", "cpp17": "accepted", "drat_trim": "rejected"},
            "verdicts": {"rust": "accepted", "cpp17": "accepted", "drat_trim": "rejected"},
            "passed": True, "cnf_sha256": "c" * 64, "proof_sha256": "d" * 64,
        }],
        "cases": [{
            "name": f"metamorphic-{i:04d}", "expected_verdict": "accepted",
            "passed": True, "cnf_sha256": "a" * 64, "proof_sha256": "b" * 64,
            "variable_permutation": [1, 2], "sign_flips": {"1": 1, "2": -1},
            "verdicts": {k: "accepted" for k in CHECKERS},
            "results": {k: {"verdict": "accepted"} for k in CHECKERS},
        } for i in range(128)],
    }
    assert validate_e23(e23) == [], "valid E23 baseline fixture rejected"
    import copy
    bad_e23 = copy.deepcopy(e23)
    bad_e23["cases"][7]["verdicts"]["cpp17"] = "rejected"
    assert validate_e23(bad_e23), "E23 checker disagreement escaped detection"
    bad_e23 = copy.deepcopy(e23)
    bad_e23["cases"][11]["proof_sha256"] = "not-a-digest"
    assert validate_e23(bad_e23), "E23 malformed proof digest escaped detection"
    bad_e23 = copy.deepcopy(e23)
    bad_e23["cases"].pop()
    assert validate_e23(bad_e23), "E23 missing case escaped detection"
    mutations = []
    def mutated(label: str, fn) -> None:
        import copy
        a, b = copy.deepcopy(e17), copy.deepcopy(e18)
        fn(a, b)
        if not validate(a, b):
            raise AssertionError(f"mutation escaped detection: {label}")
        mutations.append(label)
    mutated("single checker verdict tamper",
            lambda a, b: a["cases"][0]["results"]["cpp17"].update(verdict="rejected"))
    mutated("expected verdict flag tamper",
            lambda a, b: a["cases"][0].update(expected_verdict_match=False))
    mutated("missing E17 case", lambda a, b: a["cases"].pop())
    mutated("duplicate E18 case", lambda a, b: b["cases"].__setitem__(1, b["cases"][0].copy()))
    mutated("E18 boolean verdict tamper",
            lambda a, b: b["cases"][0]["verdicts"].update(rust=False))
    mutated("wrong pinned reference", lambda a, b: b.update(reference_commit="0" * 40))
    mutated("missing E18 case count", lambda a, b: b.update(case_count=14))
    mutated("missing E18 profile fixture", lambda a, b: b["cases"].pop(10))
    mutated("missing R25 probe", lambda a, b: b["r25_deletion_probes"].pop())
    mutated("R25 fixture hash substitution",
            lambda a, b: b["r25_deletion_probes"][0].update(formula_sha256="0" * 64))
    mutated("R25 raw output tamper",
            lambda a, b: b["r25_deletion_probes"][0]["checker_results"]["rust"].update(stdout_base64="dGFtcGVy"))
    mutated("R25 premature adjudication",
            lambda a, b: b["r25_deletion_probes"][0].update(adjudication_status="VALIDATED"))
    mutated("missing R25 probe", lambda a, b: b["r25_deletion_probes"].pop())
    mutated("R25 fixture hash substitution",
            lambda a, b: b["r25_deletion_probes"][0].update(formula_sha256="0" * 64))
    mutated("R25 retained output tamper",
            lambda a, b: b["r25_deletion_probes"][0]["checker_results"]["rust"].update(stdout_base64="dGFtcGVy"))
    mutated("R25 premature adjudication",
            lambda a, b: b["r25_deletion_probes"][0].update(adjudication_status="VALIDATED"))
    with tempfile.TemporaryDirectory(prefix="imia-e21-manifest-test-") as tmp:
        root = pathlib.Path(tmp)
        payload = root / "evidence.json"
        payload.write_text('{"ok":true}\n', encoding="utf-8")
        digest = hashlib.sha256(payload.read_bytes()).hexdigest()
        manifest = root / "SHA256SUMS"
        manifest.write_text(f"{digest}  ./evidence.json\n", encoding="utf-8")
        assert validate_manifest(manifest) == [], "valid manifest rejected"
        manifest.write_text(f"{'0' * 64}  ./evidence.json\n", encoding="utf-8")
        assert validate_manifest(manifest), "altered digest escaped detection"
        manifest.write_text(f"{digest}  ./evidence.json\n{'0' * 64}  ./SHA256SUMS\n", encoding="utf-8")
        assert any("self-entry" in error for error in validate_manifest(manifest)), "self-entry escaped detection"
        manifest.write_text("", encoding="utf-8")
        assert any("omits files" in error for error in validate_manifest(manifest)), "omitted file escaped detection"
        manifest.write_text(f"{digest}  ../evidence.json\n", encoding="utf-8")
        assert any("unsafe path" in error for error in validate_manifest(manifest)), "path traversal escaped detection"
    print(f"adversarial validator self-test: PASS ({len(mutations)} E17/E18/R25 mutations, 3 E23 mutations, and 4 manifest attacks rejected)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--e17", type=pathlib.Path)
    parser.add_argument("--e18", type=pathlib.Path)
    parser.add_argument("--e23", type=pathlib.Path)
    parser.add_argument("--e24", type=pathlib.Path)
    parser.add_argument("--e22", type=pathlib.Path)
    parser.add_argument("--manifest", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    if not args.e17 or not args.e18:
        return 0 if args.self_test else 2
    e17 = json.loads(args.e17.read_text(encoding="utf-8"))
    e18 = json.loads(args.e18.read_text(encoding="utf-8"))
    errors = validate(e17, e18)
    e23 = None
    if args.e23:
        e23 = json.loads(args.e23.read_text(encoding="utf-8"))
        errors.extend(validate_e23(e23))
    e24 = None
    if args.e24:
        e24 = json.loads(args.e24.read_text(encoding="utf-8"))
        errors.extend(validate_e24(e24))
    e22 = None
    if args.e22:
        e22 = json.loads(args.e22.read_text(encoding="utf-8"))
        errors.extend(validate_e22(e22))
    if args.manifest:
        errors.extend(validate_manifest(args.manifest))
    summary = {
        "schema": "imia-e21-adversarial-evidence-validation-v1",
        "e17_case_count": len(e17.get("cases", [])),
        "e18_case_count": len(e18.get("cases", [])),
        "r25_probe_count": len(e18.get("r25_deletion_probes", [])),
        "e23_case_count": len(e23.get("cases", [])) if e23 else 0,
        "e24_case_count": len(e24.get("cases", [])) if e24 else 0,
        "e22_case_count": len(e22.get("cases", [])) if e22 else 0,
        "reference_commit": REFERENCE_COMMIT,
        "manifest_checked": bool(args.manifest),
        "result": "PASS" if not errors else "FAIL",
        "failures": errors,
    }
    rendered = json.dumps(summary, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
