"""Deterministic shape and integrity tests for the E24 adversarial corpus."""
import base64
import hashlib
import unittest
from adversarial_proof_validation import VALID_CNF, VALID_PROOF, corpus
from validate_reproduction_evidence import CHECKERS, REFERENCE_COMMIT, validate_e24

class AdversarialProofValidationTests(unittest.TestCase):
    def test_corpus_is_deterministic_and_names_unique(self):
        a,b=corpus(),corpus()
        self.assertEqual([(x["name"],x["cnf"],x["proof"],x["expected"]) for x in a],
                         [(x["name"],x["cnf"],x["proof"],x["expected"]) for x in b])
        self.assertEqual(len({x["name"] for x in a}),len(a))
    def test_one_positive_control_and_at_least_eight_negatives(self):
        cases=corpus()
        self.assertEqual(sum(x["expected"]=="accepted" for x in cases),1)
        self.assertGreaterEqual(sum(x["expected"]=="rejected" for x in cases),8)
        control=next(x for x in cases if x["name"]=="valid_control")
        self.assertEqual(control["cnf"],VALID_CNF)
        self.assertEqual(control["proof"],VALID_PROOF)
    def test_negative_cases_differ_from_control(self):
        for case in corpus():
            if case["expected"]=="rejected":
                self.assertTrue(case["cnf"]!=VALID_CNF or case["proof"]!=VALID_PROOF,case["name"])
    def test_input_digests_are_stable(self):
        case=next(x for x in corpus() if x["name"]=="valid_control")
        self.assertEqual(hashlib.sha256(case["cnf"]).hexdigest(),hashlib.sha256(VALID_CNF).hexdigest())
        self.assertEqual(hashlib.sha256(case["proof"]).hexdigest(),hashlib.sha256(VALID_PROOF).hexdigest())
    def test_corpus_covers_syntax_and_semantics(self):
        names={x["name"] for x in corpus()}
        for name in ("satisfiable_formula_empty_clause","cnf_corrupted_to_satisfiable",
                     "proof_literal_out_of_range","proof_non_integer_token","proof_missing_terminator"):
            self.assertIn(name,names)


    def test_e24_evidence_validator_rejects_tampering(self):
        cases = []
        for item in corpus():
            expected = item["expected"]
            cases.append({
                "name": item["name"], "expected_verdict": expected, "passed": True,
                "cnf_sha256": hashlib.sha256(item["cnf"]).hexdigest(),
                "proof_sha256": hashlib.sha256(item["proof"]).hexdigest(),
                "cnf_base64": base64.b64encode(item["cnf"]).decode("ascii"),
                "proof_base64": base64.b64encode(item["proof"]).decode("ascii"),
                "cnf_bytes": len(item["cnf"]), "proof_bytes": len(item["proof"]),
                "verdicts": {checker: expected for checker in CHECKERS},
                "results": {checker: {"verdict": expected} for checker in CHECKERS},
            })
        evidence = {
            "schema": "imia-e24-adversarial-proof-validation-v1",
            "reference_commit": REFERENCE_COMMIT, "case_count": 9,
            "positive_control_count": 1, "negative_case_count": 8,
            "failure_count": 0, "failures": [], "cases": cases,
        }
        self.assertEqual(validate_e24(evidence), [])
        tampered = {**evidence, "cases": [dict(case) for case in cases]}
        tampered["cases"][1]["verdicts"] = dict(tampered["cases"][1]["verdicts"])
        tampered["cases"][1]["verdicts"]["rust"] = "accepted"
        self.assertTrue(validate_e24(tampered))
        tampered_bytes = {**evidence, "cases": [dict(case) for case in cases]}
        tampered_bytes["cases"][0]["cnf_base64"] = base64.b64encode(b"changed").decode("ascii")
        self.assertTrue(validate_e24(tampered_bytes))

if __name__=="__main__":
    unittest.main()
