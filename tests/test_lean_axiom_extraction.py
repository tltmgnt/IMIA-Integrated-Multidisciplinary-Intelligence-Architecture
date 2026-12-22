import unittest
from imia.lean_axiom_extraction import extract_axioms, evaluate_extracted_review
from imia.g6_candidate_execution import _digest, SCHEMA

def record(stdout, **extra):
    p = dict(schema=SCHEMA, theorem_name="Demo", status="LEAN_ACCEPTED",
             return_code=0, proof_registry_mutated=False, claim_promoted=False,
             proof_validity="NOT_ASSESSED", tool_output={"stdout": stdout})
    p.update(extra)
    return {"payload": p, "sha256": _digest(p)}

class ExtractionTests(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(extract_axioms(record("'Demo' depends on axioms: [propext, Classical.choice]"), "Demo"),
                         ("Classical.choice", "propext"))
        self.assertEqual(extract_axioms(record("'Demo' does not depend on any axioms"), "Demo"), ())
    def test_reject(self):
        for s in ("", "'Other' depends on axioms: [a]",
                  "'Demo' depends on axioms: [a, a]",
                  "'Demo' depends on axioms: [a,]",
                  "'Demo' depends on axioms: [a] trailing",
                  "'Demo' depends on axioms: [a]\\n'Demo' depends on axioms: [b]"):
            with self.subTest(s=s), self.assertRaises(ValueError):
                extract_axioms(record(s), "Demo")
    def test_integrity_and_identity(self):
        r = record("'Demo' depends on axioms: [a]")
        with self.assertRaises(ValueError):
            extract_axioms(r, "Other")
        r["payload"]["return_code"] = 1
        with self.assertRaises(ValueError):
            extract_axioms(r, "Demo")
