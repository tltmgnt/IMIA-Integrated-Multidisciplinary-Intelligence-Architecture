from __future__ import annotations
import copy, tempfile, unittest
from pathlib import Path
from imia.uem_scenario_engine import UEMError,UEMSearchLedger,generate_region,load_execution_matrix

class UEMScenarioEngineTests(unittest.TestCase):
    def test_matrix_inventory(self):
        m=load_execution_matrix()
        self.assertEqual((m["domain_count"],m["failure_mode_count"]),(30,25))
        self.assertEqual((m["domains"][0]["id"],m["domains"][-1]["id"]),("U01","U30"))
        self.assertEqual((m["failure_modes"][0]["id"],m["failure_modes"][-1]["id"]),("F01","F25"))
    def test_deterministic_cartesian_enumeration(self):
        axes={"domain":["U01","U02"],"failure":["F01","F02","F03"]}
        r,a=generate_region(axes,max_candidates=10); r2,b=generate_region(axes,max_candidates=10)
        self.assertEqual(r["region_id"],r2["region_id"])
        self.assertEqual([x["candidate_id"] for x in a],[x["candidate_id"] for x in b])
        self.assertEqual((r["total_candidates"],r["unenumerated_candidates"]),(6,0))
        self.assertTrue(r["enumeration_complete"])
        self.assertTrue(all(x["search_status"]=="UNEXPLORED" for x in a))
    def test_budget_exposes_unenumerated_remainder(self):
        r,_=generate_region({"a":["1","2","3"],"b":["x","y"]},max_candidates=4)
        self.assertEqual((r["total_candidates"],r["enumerated_candidates"],r["unenumerated_candidates"]),(6,4,2))
        self.assertFalse(r["enumeration_complete"])
    def test_infeasible_needs_explicit_reason(self):
        f=lambda row:("INFEASIBLE","declared constraint") if row["a"]=="bad" else ("UNKNOWN",None)
        _,rows=generate_region({"a":["bad","unknown"]},max_candidates=2,feasibility=f)
        self.assertEqual(rows[0]["search_status"],"ELIMINATED")
        self.assertEqual(rows[1]["search_status"],"UNEXPLORED")
        with self.assertRaises(UEMError):
            generate_region({"a":["bad"]},max_candidates=1,feasibility=lambda _:("INFEASIBLE",None))
    def test_search_requires_outcome_and_evidence(self):
        r,rows=generate_region({"a":["x"]},max_candidates=1); ledger=UEMSearchLedger(); ledger.add_region(r,rows)
        with self.assertRaises(UEMError): ledger.record_outcome(rows[0]["candidate_id"],"SEARCHED",outcome="done")
        ledger.record_outcome(rows[0]["candidate_id"],"SEARCHED",outcome="test executed",evidence_refs=["artifact:sha256:abc"])
        self.assertEqual(ledger.summary()["candidate_status_counts"]["SEARCHED"],1)
    def test_elimination_and_unresolved_need_rationale(self):
        r,rows=generate_region({"a":["x","y"]},max_candidates=2); ledger=UEMSearchLedger(); ledger.add_region(r,rows)
        with self.assertRaises(UEMError): ledger.record_outcome(rows[0]["candidate_id"],"ELIMINATED")
        ledger.record_outcome(rows[0]["candidate_id"],"ELIMINATED",rationale="Contradicts invariant.")
        ledger.record_outcome(rows[1]["candidate_id"],"UNRESOLVED",rationale="Budget exhausted.")
        self.assertFalse(ledger.summary()["all_candidates_resolved"])
        self.assertEqual(ledger.summary()["unresolved_candidate_count"],1)
    def test_terminal_reopen_requires_new_evidence(self):
        r,rows=generate_region({"a":["x"]},max_candidates=1); ledger=UEMSearchLedger(); ledger.add_region(r,rows)
        ledger.record_outcome(rows[0]["candidate_id"],"ELIMINATED",rationale="Constraint proof.")
        with self.assertRaises(UEMError): ledger.record_outcome(rows[0]["candidate_id"],"REOPENED")
        ledger.record_outcome(rows[0]["candidate_id"],"REOPENED",evidence_refs=["counterexample:1"])
        self.assertEqual(ledger.candidates[rows[0]["candidate_id"]]["search_status"],"REOPENED")
    def test_discovery_expands_region_and_stays_outstanding(self):
        ledger=UEMSearchLedger()
        cid=ledger.discover({"domain":"U28","interaction":"parallel-search+recovery"},
                            trigger="Unexpected duplicate receipt",evidence_ref="log:sha256:abc")
        self.assertTrue(cid.startswith("UEM-EXP-"))
        self.assertEqual(ledger.candidates[cid]["search_status"],"EXPANDED")
        self.assertEqual(ledger.summary()["outstanding_candidate_count"],1)
    def test_duplicate_discovery_rejected(self):
        ledger=UEMSearchLedger(); args={"dimensions":{"domain":"U01"},"trigger":"new","evidence_ref":"log:1"}
        ledger.discover(**args)
        with self.assertRaises(UEMError): ledger.discover(**args)
    def test_persistence_hash_chain_and_tamper_detection(self):
        r,rows=generate_region({"a":["x","y"]},max_candidates=2); ledger=UEMSearchLedger(); ledger.add_region(r,rows)
        ledger.record_outcome(rows[0]["candidate_id"],"SEARCHED",outcome="observed",evidence_refs=["test:1"])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger.json"; ledger.save(p); restored=UEMSearchLedger.load(p)
        self.assertEqual(restored.summary(),ledger.summary())
        altered=copy.deepcopy(ledger.to_dict()); altered["candidates"][rows[0]["candidate_id"]]["search_status"]="PASS"
        with self.assertRaises(UEMError): UEMSearchLedger.from_dict(altered)
        altered=copy.deepcopy(ledger.to_dict()); altered["events"][0]["event"]["kind"]="tampered"
        with self.assertRaises(UEMError): UEMSearchLedger.from_dict(altered)
    def test_region_partition_must_match_cartesian_domain(self):
        from imia.uem_scenario_engine import build_upae_certificate
        region, rows = generate_region({"x": ["a", "b"]}, max_candidates=1)
        malformed = dict(region, total_candidates=3)
        with self.assertRaises(UEMError):
            build_upae_certificate(malformed, rows)
        malformed = dict(region, candidate_ids=["not-the-generated-id"])
        with self.assertRaises(UEMError):
            UEMSearchLedger().add_region(malformed, rows)

    def test_ledger_rejects_orphan_or_reassigned_candidates(self):
        region, rows = generate_region({"x": ["a", "b"]}, max_candidates=2)
        ledger = UEMSearchLedger()
        ledger.add_region(region, rows)
        altered = copy.deepcopy(ledger.to_dict())
        altered["regions"][region["region_id"]]["candidate_ids"].pop()
        from imia.uem_scenario_engine import _digest
        altered["snapshot_sha256"] = _digest({k: v for k, v in altered.items() if k != "snapshot_sha256"})
        with self.assertRaises(UEMError):
            UEMSearchLedger.from_dict(altered)

    def test_generated_ids_do_not_allocate_canonical_events(self):
        _,rows=generate_region({"domain":["U01"]},max_candidates=1)
        self.assertTrue(rows[0]["candidate_id"].startswith("UEM-SCN-"))
        self.assertNotEqual(rows[0]["candidate_id"],"E001")
    def test_invalid_axes_and_budget_rejected(self):
        for axes,budget in (({},1),({"x":[]},1),({"x":["a","a"]},1),({"x":["a"]},0),({"x":["a"]},True)):
            with self.subTest(axes=axes,budget=budget),self.assertRaises(UEMError):
                generate_region(axes,max_candidates=budget)


    def test_upae_certificate_accounts_for_omitted_candidates(self):
        from imia.uem_scenario_engine import build_upae_certificate, verify_upae_certificate
        region, rows = generate_region({"domain": ["U01", "U02"], "failure": ["F01", "F02"]},
                                       max_candidates=3)
        certificate = build_upae_certificate(region, rows)
        self.assertEqual(certificate["declared_candidate_count"], 4)
        self.assertEqual(certificate["enumerated_candidate_count"], 3)
        self.assertEqual(certificate["unenumerated_candidate_count"], 1)
        self.assertFalse(certificate["enumeration_complete"])
        self.assertTrue(verify_upae_certificate(region, rows, certificate))
        altered = dict(certificate, unenumerated_candidate_count=0)
        self.assertFalse(verify_upae_certificate(region, rows, altered))

    def test_upae_certificate_rejects_duplicate_or_foreign_candidates(self):
        from imia.uem_scenario_engine import build_upae_certificate
        region, rows = generate_region({"a": ["x", "y"]}, max_candidates=2)
        with self.assertRaises(UEMError):
            build_upae_certificate(region, [rows[0], rows[0]])
        foreign = dict(rows[0], region_id="another-region")
        with self.assertRaises(UEMError):
            build_upae_certificate(region, [foreign, rows[1]])

if __name__=="__main__": unittest.main()
