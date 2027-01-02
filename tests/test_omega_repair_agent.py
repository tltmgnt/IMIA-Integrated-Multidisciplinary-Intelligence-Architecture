import unittest
from tools.omega_repair_agent import Check, Decision, classify

def pr(state="open", merged=False, head="abc"):
    return {"state":state,"merged":merged,"head":{"sha":head}}

class DecisionTests(unittest.TestCase):
    def test_empty_is_inconclusive(self):
        self.assertEqual(classify(pr(),[])[0],Decision.INCONCLUSIVE)
    def test_stale_evidence_revalidates(self):
        self.assertEqual(classify(pr(head="new"),[Check("ci","completed","success","old")])[0],Decision.REVALIDATE)
    def test_failure_rejects(self):
        self.assertEqual(classify(pr(),[Check("lean","completed","failure","abc")])[0],Decision.REJECT)
    def test_pending_is_inconclusive(self):
        self.assertEqual(classify(pr(),[Check("ci","queued",None,"abc")])[0],Decision.INCONCLUSIVE)
    def test_current_head_success_accepts_observed_checks(self):
        self.assertEqual(classify(pr(),[Check("ci","completed","success","abc")])[0],Decision.ACCEPT)
    def test_closed_or_merged_blocks(self):
        self.assertEqual(classify(pr(state="closed"),[])[0],Decision.BLOCKED)
        self.assertEqual(classify(pr(merged=True),[])[0],Decision.BLOCKED)

if __name__=="__main__": unittest.main()
