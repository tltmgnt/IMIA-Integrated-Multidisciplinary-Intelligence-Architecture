"""End-to-end graph assessment with real Lean and a test-only signing key."""
import os
import shutil
import hmac
import unittest
from dataclasses import replace

from imia.lean_runner import run_lean, digest
from imia.lean_integrity import audit_command
from imia.artifact_binding import ArtifactBundle
from imia.assumption_closure import Assumption
from imia.execution_attestation import ExecutionStatement, statement_bytes
from imia.verification_provenance import VerificationProvenance
from imia.evidence_policy import EvidencePolicy
from imia.prover_evidence import ProverEvidence
from imia.proof_obligations import Obligation, State
from imia.statement_correspondence import StatementStructure
from imia.semantic_review import SemanticReview
from imia.semantic_registry import ReviewRegistry
from imia.theorem_correspondence import TheoremCorrespondence
from imia.execution_correspondence import ExecutionBinding
from imia.replay_gate import assess_replay_gate


@unittest.skipUnless(os.environ.get("IMIA_REAL_LEAN") == "1",
                     "set IMIA_REAL_LEAN=1 to run real Lean")
class AuthenticatedGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe = shutil.which("lean")
        if not cls.exe:
            raise RuntimeError("Lean required")

    def sign(self, data):
        return hmac.digest(b"test-only-key", data, "sha256")

    def fixture(self):
        items, statements, bundles, records, bindings = [], {}, {}, {}, {}
        evidence, runs, names, reviewed = {}, {}, {}, {}
        reviews = ReviewRegistry()
        deps = digest(b"test dependencies")
        for oid in ("a", "b", "unreachable"):
            name = "demo" + oid
            source = ("source " + oid).encode()
            theorem = ("theorem " + name + " : True := ").encode()
            candidate = b"by trivial" + audit_command(name)
            run = run_lean(theorem, candidate, executable=self.exe)
            self.assertTrue(run.successful, run.stderr + run.stdout)
            result = run.result_bytes()
            formal = StatementStructure(name + " : True", (), (), ())
            original = StatementStructure("claim " + oid, (), (), ())
            p = VerificationProvenance(digest(candidate), digest(theorem),
                "lean-test", deps, "test-verifier", "run-" + oid)
            statement = ExecutionStatement(p, ("base",), (Assumption("base"),),
                                           digest(result), "success")
            items.append(Obligation(oid, "test", "claim " + oid, digest(source),
                                    ("b",) if oid == "a" else ()))
            statements[oid] = (original, formal)
            reviews.append(SemanticReview(oid, original, formal, "reviewer",
                                          "Test correspondence", "ACCEPTED"))
            bundles[oid] = ArtifactBundle(oid, source, candidate, theorem, result,
                                          formal, statement)
            records[oid] = TheoremCorrespondence(oid, digest(source), formal,
                digest(theorem), digest(candidate), "reviewer", "Test mapping", "ACCEPTED")
            bindings[oid] = ExecutionBinding(oid, p.run_id, p.environment_id,
                p.toolchain, deps, digest(result))
            evidence[oid] = ProverEvidence(oid, statement, self.sign(statement_bytes(statement)))
            runs[oid], names[oid] = run, name
            reviewed[oid] = (name, digest(theorem), digest(candidate))
        policy = EvidencePolicy("lean-test", deps, frozenset({"test-verifier"}),
                                frozenset({"base"}))
        return dict(items=items, root="a", reviews=reviews, statements=statements,
            bundles=bundles, trusted_assumptions=frozenset({"base"}),
            correspondences=records, execution_bindings=bindings, evidence=evidence,
            policy=policy, producer_environment="test-producer",
            authenticate=lambda data, receipt: hmac.compare_digest(self.sign(data), receipt),
            runs=runs, theorem_names=names, allowed_axioms=frozenset(),
            reviewed_bindings=reviewed, executable=self.exe)

    def test_real_graph_and_tampering(self):
        f = self.fixture()
        gate = assess_replay_gate(**f)
        self.assertTrue(gate.review_ready, gate)
        self.assertEqual({oid for oid, _ in gate.replays}, {"a", "b"})
        self.assertEqual(gate.proof_validity, "NOT_ASSESSED")
        self.assertTrue(all(i.state == State.OPEN for i in f["items"]))

        original = f["evidence"]["b"]
        f["evidence"]["b"] = replace(original, attestation=b"invalid")
        self.assertFalse(assess_replay_gate(**f).review_ready)
        f["evidence"]["b"] = original
        del f["execution_bindings"]["b"]
        self.assertFalse(assess_replay_gate(**f).review_ready)

    def test_unreachable_evidence_and_missing_review_binding(self):
        f = self.fixture()
        del f["evidence"]["unreachable"]
        self.assertTrue(assess_replay_gate(**f).review_ready)
        del f["reviewed_bindings"]["b"]
        self.assertFalse(assess_replay_gate(**f).review_ready)
