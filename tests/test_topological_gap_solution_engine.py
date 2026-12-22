"""Synthetic tests for TGA gap-to-solution planning."""
import unittest
from dataclasses import replace

from imia.topological_gap_solution_engine import (
    GapObligation, MathEdge, MathNode, MathematicalState, ResearchAction,
    assess_gap_reduction, evaluate_topological_gaps, validate_gap_reduction_report,
    validate_topological_gap_report,
)

SHA = lambda text: __import__("hashlib").sha256(text.encode()).hexdigest()
STATEMENT = SHA("theorem statement")


def state(state_id, nodes, edges=(), assumptions=(), evidence=(), verified=()):
    return MathematicalState(
        state_id, "RH", "RH-main", 1, STATEMENT, tuple(nodes), tuple(edges),
        tuple(assumptions), tuple(evidence), tuple(verified),
    )


def fixture():
    n1 = MathNode("definition", "definition", "Definition", SHA("definition"))
    n2 = MathNode("lemma", "lemma", "Required lemma", SHA("lemma"), ("A1",))
    target = state("target", [n1, n2], [MathEdge("definition", "lemma", "implies")],
                   ("A1",), ("artifact-1",))
    current = state("current", [n1])
    baseline = evaluate_topological_gaps("eval-1", current, target, (), ())
    return current, target, baseline


class TopologicalGapSolutionTests(unittest.TestCase):
    def test_detects_missing_target_node(self):
        c, t, r = fixture()
        self.assertIn("lemma", r.missing_nodes)

    def test_detects_missing_edge(self):
        c, t, r = fixture()
        self.assertEqual(r.missing_edges, (("definition", "lemma", "implies"),))

    def test_detects_missing_assumption(self):
        c, t, r = fixture()
        self.assertEqual(r.missing_assumptions, ("A1",))

    def test_detects_missing_evidence(self):
        c, t, r = fixture()
        self.assertEqual(r.missing_evidence_gaps, ("artifact-1",))

    def test_emits_machine_readable_gap_obligations(self):
        c, t, r = fixture()
        self.assertGreaterEqual(len(r.gaps), 4)
        for gap in r.gaps:
            gap.validate()

    def test_ranks_actions_deterministically(self):
        c, t, r = fixture()
        gap = r.gaps[0]
        actions = (
            ResearchAction("slow", gap.gap_id, "survey", .2, .2, .2, .5, 2, .2),
            ResearchAction("fast", gap.gap_id, "derive", .9, .8, .9, .1, 1, .1),
        )
        ranked = evaluate_topological_gaps("eval-2", c, t, (), actions)
        self.assertEqual(ranked.ranked_actions[0].action_id, "fast")

    def test_rejects_mismatched_theorem_versions(self):
        c, t, _ = fixture()
        with self.assertRaises(ValueError):
            evaluate_topological_gaps("bad", c, replace(t, statement_version=2), (), ())

    def test_rejects_duplicate_node_ids(self):
        c, t, _ = fixture()
        bad = replace(c, nodes=c.nodes + c.nodes)
        with self.assertRaises(ValueError):
            bad.validate()

    def test_rejects_edge_to_unknown_node(self):
        c, t, _ = fixture()
        bad = replace(c, edges=(MathEdge("definition", "unknown", "depends"),))
        with self.assertRaises(ValueError):
            bad.validate()

    def test_rejects_duplicate_obligation_ids(self):
        c, t, r = fixture()
        gap = r.gaps[0]
        with self.assertRaises(ValueError):
            evaluate_topological_gaps("dup", c, t, (gap, gap), ())

    def test_rejects_obligation_wrong_statement_digest(self):
        c, t, r = fixture()
        gap = replace(r.gaps[0], statement_sha256=SHA("wrong"))
        with self.assertRaises(ValueError):
            evaluate_topological_gaps("bad-ob", c, t, (gap,), ())

    def test_rejects_action_for_unknown_gap(self):
        c, t, _ = fixture()
        action = ResearchAction("a", "not-a-gap", "strategy", .5, .5, .5, .5, 1, .1)
        with self.assertRaises(ValueError):
            evaluate_topological_gaps("bad-action", c, t, (), (action,))

    def test_verified_obligation_status_counts_in_report(self):
        c, t, _ = fixture()
        gid = __import__("imia.topological_gap_solution_engine",
                         fromlist=["_gap_id"])._gap_id("MISSING_NODE", "lemma", STATEMENT)
        ob = GapObligation("ob-verified", gid, "RH", "RH-main", 1, STATEMENT,
                           "MISSING_NODE", "Lemma established", "review", "VERIFIED")
        r = evaluate_topological_gaps("verified", c, t, (ob,), ())
        self.assertEqual(r.verified_gap_count, 1)

    def test_no_gaps_still_requires_formal_verification(self):
        n = MathNode("n", "theorem", "Target theorem", STATEMENT)
        c = state("c", [n])
        t = state("t", [n])
        r = evaluate_topological_gaps("complete", c, t, (), ())
        self.assertEqual(r.decision, "STRUCTURAL_TARGET_MATCH_REQUIRES_FORMAL_VERIFICATION")

    def test_new_gap_is_not_counted_as_verified_reduction(self):
        c, t, baseline = fixture()
        updated = evaluate_topological_gaps("updated", c, t, (), ())
        reduction = assess_gap_reduction(baseline, updated)
        self.assertEqual(reduction.verified_gap_reduction, 0)
        self.assertEqual(reduction.decision, "NO_VERIFIED_GAP_REDUCTION_ESTABLISHED")

    def test_gap_reduction_requires_explicit_verified_row(self):
        c, t, baseline = fixture()
        verified_rows = tuple(replace(x, status="VERIFIED") for x in baseline.gaps)
        updated = evaluate_topological_gaps("verified-update", c, t, verified_rows, ())
        reduction = assess_gap_reduction(baseline, updated)
        self.assertEqual(reduction.verified_gap_reduction, len(baseline.gaps))
        self.assertEqual(reduction.decision, "VERIFIED_GAP_REDUCTION_RECORDED")

    def test_report_digest_tampering_rejected(self):
        c, t, r = fixture()
        with self.assertRaises(ValueError):
            validate_topological_gap_report(replace(r, structural_gap_count=999))

    def test_reduction_digest_tampering_rejected(self):
        c, t, r = fixture()
        reduction = assess_gap_reduction(r, r)
        with self.assertRaises(ValueError):
            validate_gap_reduction_report(replace(reduction, remaining_gap_count=9))

    def test_proof_state_is_never_promoted(self):
        c, t, r = fixture()
        self.assertEqual(r.proof_validity, "NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution, "NOT_ASSESSED")
        self.assertFalse(r.claim_state_mutated)


if __name__ == "__main__":
    unittest.main()
