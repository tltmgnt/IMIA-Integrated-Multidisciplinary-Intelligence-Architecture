import unittest
from imia.lean_runner import LeanRun, digest, lean_source
from imia.lean_integrity import audit_command, assess_integrity


class IntegrityTests(unittest.TestCase):
    def assess(self, output, allowed=frozenset()):
        theorem = b"theorem t : True := "
        candidate = b"by trivial" + audit_command("t")
        run = LeanRun(digest(lean_source(theorem, candidate)), digest(candidate),
                      digest(theorem), 0, output, "", False)
        return assess_integrity(run, theorem=theorem, candidate=candidate,
            result=run.result_bytes(), theorem_name="t", allowed_axioms=allowed)

    def test_no_axioms(self):
        self.assertTrue(self.assess("'t' does not depend on any axioms").accepted)

    def test_allowed_and_forbidden(self):
        report = "'t' depends on axioms: [propext, Classical.choice]"
        self.assertTrue(self.assess(report, frozenset({"propext", "Classical.choice"})).accepted)
        self.assertFalse(self.assess(report).accepted)
        self.assertFalse(self.assess("'t' depends on axioms: [sorryAx]",
                                     frozenset({"sorryAx"})).accepted)

    def test_missing_ambiguous_and_malformed(self):
        for report in ("'other' does not depend on any axioms",
                       "'t' does not depend on any axioms\n"
                       "'t' does not depend on any axioms",
                       "'t' depends on axioms: [propext, ]"):
            self.assertFalse(self.assess(report).accepted)

    def test_invalid_name(self):
        with self.assertRaises(ValueError):
            audit_command("t\n#print axioms other")
