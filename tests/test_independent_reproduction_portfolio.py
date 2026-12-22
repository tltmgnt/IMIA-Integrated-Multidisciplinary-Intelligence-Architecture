import hashlib, json, unittest
from dataclasses import asdict, replace
from imia.independent_kernel_replay import IndependentReplayRecord, IndependentReplayRegistry
from imia.proof_obligation_closure import ObligationSpec, ProofObligationClosureReport
from imia.independent_reproduction_portfolio import (
    assess_independent_reproduction_portfolio, validate_independent_reproduction_portfolio,
)
SHA="a"*64
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False,default=str).encode()).hexdigest()
def obligation():
    return ObligationSpec("root","claim","riemann-hypothesis","stmt-root",1,"b"*64,SHA)
def closure():
    fields={"claim_id":"claim","root_obligations":("root",),"reachable_obligations":("root",),
        "evidence":(),"missing_obligations":(),"unresolved_obligations":(),
        "blocked_dependencies":(),"declared_assumptions":(),"cycles":(),
        "evidence_coverage":1.0,
        "decision":"ALL_REACHABLE_OBLIGATIONS_HAVE_LEAN_EVIDENCE_REQUIRES_PROOF_REVIEW",
        "proof_validity":"NOT_ASSESSED","theorem_resolution":"NOT_ASSESSED","claim_state_mutated":False}
    return ProofObligationClosureReport(**fields,report_sha256=digest(fields))
def replay(rid,runner,env,status="INDEPENDENT_REPLAY_CONFIRMED",statement_id="stmt-root",source=SHA):
    fields={"replay_id":rid,"original_attestation_id":"attestation-original",
        "candidate_id":"candidate-root","statement_id":statement_id,"statement_version":1,
        "source_sha256":source,"original_execution_sha256":"c"*64,
        "replay_runner_id":runner,"environment_id":env,"status":status,
        "reasons":("synthetic test record",),"proof_validity":"NOT_VERIFIED",
        "claim_state_mutated":False}
    return IndependentReplayRecord(**fields,result_sha256=digest(fields))
def assess(records, assignments=None, obligations=None, closure_report=None, minimum=2):
    registry=IndependentReplayRegistry(tuple(records))
    ids=tuple(x.replay_id for x in records)
    return assess_independent_reproduction_portfolio("portfolio-1",obligations or [obligation()],
        closure_report or closure(),registry,assignments or {"root":ids},minimum_replays=minimum)
class IndependentReproductionPortfolioTests(unittest.TestCase):
    def pair(self):
        return [replay("r1","runner-1","env-1"),replay("r2","runner-2","env-2")]
    def test_two_distinct_confirmed_replays_pass(self):
        report=assess(self.pair())
        self.assertEqual(report.decision,"PORTFOLIO_REPRODUCED_INDEPENDENTLY_REQUIRES_FINAL_PROOF_REVIEW")
        self.assertEqual(report.reproduced_obligation_count,1)
    def test_one_replay_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"fewer"):
            assess([self.pair()[0]])
    def test_duplicate_runner_is_rejected(self):
        records=[replay("r1","runner-1","env-1"),replay("r2","runner-1","env-2")]
        with self.assertRaisesRegex(ValueError,"distinct runner"):
            assess(records)
    def test_duplicate_environment_is_rejected(self):
        records=[replay("r1","runner-1","env-1"),replay("r2","runner-2","env-1")]
        with self.assertRaisesRegex(ValueError,"distinct runner"):
            assess(records)
    def test_replay_statement_mismatch_rejected(self):
        records=[self.pair()[0],replay("r2","runner-2","env-2",statement_id="other")]
        with self.assertRaisesRegex(ValueError,"exact obligation"):
            assess(records)
    def test_replay_source_mismatch_rejected(self):
        records=[self.pair()[0],replay("r2","runner-2","env-2",source="d"*64)]
        with self.assertRaisesRegex(ValueError,"exact obligation"):
            assess(records)
    def test_rejected_replay_blocks_portfolio(self):
        records=[self.pair()[0],replay("r2","runner-2","env-2",status="REPLAY_REJECTED")]
        report=assess(records)
        self.assertEqual(report.decision,"PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED")
    def test_mismatch_blocks_portfolio(self):
        records=[self.pair()[0],replay("r2","runner-2","env-2",status="REPLAY_MISMATCH")]
        self.assertEqual(assess(records).blocked_obligation_count,1)
    def test_inconclusive_replay_blocks_portfolio(self):
        records=[self.pair()[0],replay("r2","runner-2","env-2",status="REPLAY_INCONCLUSIVE")]
        self.assertEqual(assess(records).decision,"PORTFOLIO_INDEPENDENT_REPRODUCTION_BLOCKED")
    def test_replay_cannot_be_reused_across_obligations(self):
        rows=[obligation(),replace(obligation(),obligation_id="lemma",claim_id="claim")]
        c=closure()
        # Extend the closure's reachable obligation set and recompute its integrity digest.
        fields={k:v for k,v in asdict(c).items() if k!="report_sha256"}
        fields["reachable_obligations"]=("lemma","root")
        fields["root_obligations"]=("lemma","root")
        c=ProofObligationClosureReport(**fields,report_sha256=digest(fields))
        rec=self.pair()
        with self.assertRaisesRegex(ValueError,"every reachable"):
            assess(rec,{"root":("r1","r2"),"lemma":("r1",)},rows,c)
    def test_missing_reachable_obligation_assignment_rejected(self):
        rows=[obligation(),replace(obligation(),obligation_id="lemma")]
        c=closure()
        fields={k:v for k,v in asdict(c).items() if k!="report_sha256"}
        fields["reachable_obligations"]=("lemma","root")
        fields["root_obligations"]=("lemma","root")
        c=ProofObligationClosureReport(**fields,report_sha256=digest(fields))
        with self.assertRaisesRegex(ValueError,"every reachable"):
            assess(self.pair(),{"root":("r1","r2")},rows,c)
    def test_unassigned_registry_record_rejected(self):
        records=self.pair()+[replay("r3","runner-3","env-3")]
        with self.assertRaisesRegex(ValueError,"assigned exactly"):
            assess(records,{"root":("r1","r2")})
    def test_invalid_minimum_replay_count_rejected(self):
        with self.assertRaisesRegex(ValueError,"minimum_replays"):
            assess(self.pair(),minimum=1)
    def test_portfolio_report_tampering_detected(self):
        report=assess(self.pair())
        with self.assertRaisesRegex(ValueError,"count mismatch|digest"):
            validate_independent_reproduction_portfolio(replace(report,blocked_obligation_count=1))
    def test_theorem_state_never_promoted(self):
        report=assess(self.pair())
        self.assertEqual(report.proof_validity,"NOT_VERIFIED")
        self.assertEqual(report.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(report.claim_state_mutated)
if __name__=="__main__": unittest.main()
