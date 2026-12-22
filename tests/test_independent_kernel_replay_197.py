import dataclasses, hashlib, hmac, json, unittest
from imia.independent_kernel_replay_197 import ReplayRequest, ReplayReceipt, assess_replay, evaluate_independent_replays
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS

def sha(x): return hashlib.sha256(x.encode()).hexdigest()
def enc(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def pair(i):
    q=ReplayRequest(f"r{i}",f"n{i}",OPEN_PROBLEM_IDS[0],"stmt",1,sha("statement"),"candidate","Main.target",sha("source"),sha("project"),sha("toolchain"),("lake","env","lean"),f"runner{i}",f"org{i}",f"env{i}",sha(f"env{i}"),60)
    d=dict(replay_id=q.replay_id,nonce=q.nonce,problem_id=q.problem_id,statement_id=q.statement_id,statement_version=q.statement_version,statement_sha256=q.statement_sha256,candidate_id=q.candidate_id,theorem_name=q.theorem_name,source_sha256=q.source_sha256,project_manifest_sha256=q.project_manifest_sha256,toolchain_manifest_sha256=q.toolchain_manifest_sha256,command_sha256=hashlib.sha256(enc(q.command)).hexdigest(),executable_sha256=sha("exe"),runner_id=q.runner_id,organization=q.organization,environment_id=q.environment_id,environment_sha256=q.environment_sha256,started_at_utc="2026-12-22T00:00:00+00:00",completed_at_utc="2026-12-22T00:00:01+00:00",returncode=0,timed_out=False,stdout_sha256=sha("out"),stderr_sha256=sha("err"),key_id="trusted")
    provisional=ReplayReceipt(**d,signature_hmac_sha256="0"*64)
    sig=hmac.new(b"k"*32,enc(provisional.unsigned()),hashlib.sha256).hexdigest()
    return ReplayReceipt(**d,signature_hmac_sha256=sig),q

class Replay197Tests(unittest.TestCase):
    def pairs(self): return (pair(1),pair(2))
    def evaluate(self,rows=None,keys=None):
        rows=rows or self.pairs()
        return evaluate_independent_replays(OPEN_PROBLEM_IDS[0],"stmt",1,sha("statement"),sha("source"),sha("project"),sha("toolchain"),rows,keys or {"trusted":b"k"*32})
    def test_two_signed_replays_ready(self): self.assertEqual(self.evaluate().decision,"SIGNED_REPLAY_EVIDENCE_RECORDED_REQUIRES_EXTERNAL_KERNEL_AND_PROOF_REVIEW")
    def test_proof_not_verified(self): self.assertEqual(self.evaluate().proof_validity,"NOT_VERIFIED")
    def test_theorem_not_assessed(self): self.assertEqual(self.evaluate().theorem_resolution,"NOT_ASSESSED")
    def test_claim_not_mutated(self): self.assertFalse(self.evaluate().claim_state_mutated)
    def test_unknown_key_blocks(self): self.assertFalse(assess_replay(*self.pairs()[0][:1],expected=self.pairs()[0][1],trusted_keys={}).authenticated)
    def test_bad_signature_blocks(self):
        r,q=self.pairs()[0]; bad=dataclasses.replace(r,signature_hmac_sha256=sha("bad"))
        self.assertFalse(assess_replay(bad,expected=q,trusted_keys={"trusted":b"k"*32}).authenticated)
    def test_nonzero_exit_blocks(self):
        r,q=self.pairs()[0]; bad=dataclasses.replace(r,returncode=1)
        unsigned=bad.unsigned(); sig=hmac.new(b"k"*32,enc(unsigned),hashlib.sha256).hexdigest()
        self.assertFalse(assess_replay(dataclasses.replace(bad,signature_hmac_sha256=sig),expected=q,trusted_keys={"trusted":b"k"*32}).execution_accepted)
    def test_timeout_blocks(self):
        r,q=self.pairs()[0]; bad=dataclasses.replace(r,timed_out=True)
        sig=hmac.new(b"k"*32,enc(bad.unsigned()),hashlib.sha256).hexdigest()
        self.assertFalse(assess_replay(dataclasses.replace(bad,signature_hmac_sha256=sig),expected=q,trusted_keys={"trusted":b"k"*32}).execution_accepted)
    def test_source_binding_mismatch(self):
        r,q=self.pairs()[0]; changed=dataclasses.replace(q,source_sha256=sha("different"))
        self.assertFalse(assess_replay(r,expected=changed,trusted_keys={"trusted":b"k"*32}).exact_binding)
    def test_statement_mismatch_rejected(self):
        rows=list(self.pairs()); rows[1]=(rows[1][0],dataclasses.replace(rows[1][1],statement_sha256=sha("other")))
        with self.assertRaises(ValueError): self.evaluate(tuple(rows))
    def test_runner_reuse_not_independent(self):
        rows=list(self.pairs()); rows[1]=(rows[1][0],dataclasses.replace(rows[1][1],runner_id=rows[0][1].runner_id))
        self.assertEqual(self.evaluate(tuple(rows)).decision,"INDEPENDENT_KERNEL_REPLAY_INCOMPLETE")
    def test_organization_reuse_not_independent(self):
        rows=list(self.pairs()); rows[1]=(rows[1][0],dataclasses.replace(rows[1][1],organization=rows[0][1].organization))
        self.assertEqual(self.evaluate(tuple(rows)).decision,"INDEPENDENT_KERNEL_REPLAY_INCOMPLETE")
    def test_environment_reuse_not_independent(self):
        rows=list(self.pairs()); rows[1]=(rows[1][0],dataclasses.replace(rows[1][1],environment_id=rows[0][1].environment_id))
        self.assertEqual(self.evaluate(tuple(rows)).decision,"INDEPENDENT_KERNEL_REPLAY_INCOMPLETE")
    def test_reused_nonce_rejected(self):
        rows=list(self.pairs()); rows[1]=(rows[1][0],dataclasses.replace(rows[1][1],nonce=rows[0][1].nonce))
        with self.assertRaises(ValueError): self.evaluate(tuple(rows))
    def test_reused_replay_id_rejected(self):
        rows=list(self.pairs()); rows[1]=(rows[1][0],dataclasses.replace(rows[1][1],replay_id=rows[0][1].replay_id))
        with self.assertRaises(ValueError): self.evaluate(tuple(rows))
    def test_missing_second_replay_not_ready(self): self.assertEqual(self.evaluate(self.pairs()[:1]).decision,"INDEPENDENT_KERNEL_REPLAY_INCOMPLETE")
    def test_solved_problem_excluded(self):
        q=self.pairs()[0][1]
        with self.assertRaises(ValueError): dataclasses.replace(q,problem_id="poincare-conjecture").validate()
    def test_invalid_digest_rejected(self):
        q=self.pairs()[0][1]
        with self.assertRaises(ValueError): dataclasses.replace(q,source_sha256="bad").validate()
    def test_report_tampering_detected(self):
        from imia.independent_kernel_replay_197 import validate_replay_report
        report=self.evaluate()
        with self.assertRaises(ValueError): validate_replay_report(dataclasses.replace(report,runner_count=99))
