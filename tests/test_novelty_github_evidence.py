from __future__ import annotations
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from collect_novelty_github_evidence import collect, parse_clusters
TICK=chr(96)
class NoveltyGitHubEvidenceTests(unittest.TestCase):
    def test_extracts_cluster_pr_and_paths(self):
        text=("### N-001 — Example\n**Evidence:** "+TICK+"src/a.py"+TICK+", PR #12.\n"
              "### N-002 — Other\n**Evidence:** PR #13 and PR #13.\n")
        rows=parse_clusters(text)
        self.assertEqual(rows[0]["pr_numbers"],[12])
        self.assertEqual(rows[0]["cited_paths"],["src/a.py"])
        self.assertEqual(rows[1]["pr_numbers"],[13])
    def test_binds_head_and_merge_checks_to_exact_shas(self):
        calls=[]
        def fake(url,token):
            calls.append(url)
            if url.endswith("/pulls/7"):
                return {"state":"closed","merged_at":"2026-12-30T00:00:00Z",
                        "head":{"sha":"a"*40},"merge_commit_sha":"b"*40}
            sha=url.split("/commits/")[1].split("/")[0]
            return {"check_runs":[{"name":"unit","status":"completed","conclusion":"success"}]}
        report=collect("owner/repo","### N-001 — Demo\n**Evidence:** PR #7.\n","secret",fake)
        pr=report["clusters"][0]["pull_requests"][0]
        self.assertEqual(pr["head_checks"]["tested_sha"],"a"*40)
        self.assertEqual(pr["merge_checks"]["tested_sha"],"b"*40)
        self.assertEqual(pr["head_checks"]["state"],"SUCCESS")
        self.assertEqual(pr["merge_checks"]["state"],"SUCCESS")
        self.assertEqual(len(calls),3)
    def test_failure_is_not_success(self):
        def fake(url,token):
            if url.endswith("/pulls/8"): return {"state":"open","head":{"sha":"c"*40}}
            return {"check_runs":[{"name":"ci","status":"completed","conclusion":"failure"}]}
        report=collect("owner/repo","### N-001 — Demo\n**Evidence:** PR #8.\n","x",fake)
        self.assertEqual(report["clusters"][0]["pull_requests"][0]["head_checks"]["state"],"FAILURE")
    def test_no_pr_reference_does_not_call_api(self):
        report=collect("owner/repo","### N-001 — Demo\n**Evidence:** local review.\n","x",
                       lambda u,t:self.fail("unexpected API request"))
        self.assertEqual(report["clusters"][0]["pull_requests"],[])
if __name__=="__main__": unittest.main()
