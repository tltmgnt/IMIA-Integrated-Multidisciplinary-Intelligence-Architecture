"""Synthetic trust-registry and reviewer-federation tests."""
import unittest
from dataclasses import replace
from imia.institutional_trust_registry_208 import (
    OrganizationRecord, ReviewerRecord, SigningKeyRecord, RegistrySnapshot,
    ReviewerAuthorizationReceipt, RegistryEvent, RegistryBackend,
    create_registry_event, append_registry_event, verify_reviewer_federation,
    canonical_bytes, digest, make_milestone_207_authority_lookup,
)
from imia.end_to_end_millennium_validation import OPEN_PROBLEM_IDS

def h(s):
    import hashlib
    return hashlib.sha256(s.encode()).hexdigest()

class TrustRegistryTests(unittest.TestCase):
    def setUp(self):
        self.now="2026-12-22T12:00:00Z"
        self.orgs=(OrganizationRecord("org-a","Institute A","US"),
                   OrganizationRecord("org-b","Institute B","UK"))
        self.reviewers=(ReviewerRecord("rev-a","org-a",("EXTERNAL_REVIEWER",),
                         ("MATHEMATICAL_REVIEW",),"credential-a"),
                        ReviewerRecord("rev-b","org-b",("EXTERNAL_REVIEWER",),
                         ("MATHEMATICAL_REVIEW",),"credential-b"))
        self.keys=(SigningKeyRecord("key-a","rev-a","Ed25519",h("pub-a"),"ACTIVE",
                    "2026-01-01T00:00:00Z","2027-01-01T00:00:00Z"),
                   SigningKeyRecord("key-b","rev-b","Ed25519",h("pub-b"),"ACTIVE",
                    "2026-01-01T00:00:00Z","2027-01-01T00:00:00Z"))
        self.registry=RegistrySnapshot(self.orgs,self.reviewers,self.keys).validate()
        self.problem=OPEN_PROBLEM_IDS[0]; self.pkg=h("package"); self.ev=h("evidence")
    def receipt(self, reviewer, org, key, nonce, decision="APPROVE"):
        return ReviewerAuthorizationReceipt("receipt-"+reviewer,self.problem,self.pkg,self.ev,
            reviewer,org,"EXTERNAL_REVIEWER","MATHEMATICAL_REVIEW",key,decision,
            "2026-12-22T10:00:00Z","2026-12-23T10:00:00Z",nonce,"sig")
    def assess(self, receipts, registry=None, consume=None, verifier=None, minimum=2):
        return verify_reviewer_federation(receipts,registry=registry or self.registry,
            expected_problem_id=self.problem,expected_package_sha256=self.pkg,
            expected_evidence_sha256=self.ev,required_scope="MATHEMATICAL_REVIEW",
            minimum_independent_organizations=minimum,
            trusted_signature_verifier=verifier or (lambda *a:True),
            consume_nonce=consume or (lambda *a:True),now_utc=self.now)
    def test_two_independent_organizations_accept(self):
        r=self.assess((self.receipt("rev-a","org-a","key-a","n-a"),
                       self.receipt("rev-b","org-b","key-b","n-b")))
        self.assertTrue(r.accepted); self.assertEqual(len(r.accepted_organization_ids),2)
    def test_single_organization_insufficient(self):
        orgs=(self.orgs[0],)
        reviewers=(self.reviewers[0],replace(self.reviewers[1],reviewer_id="rev-c",organization_id="org-a"))
        keys=(self.keys[0],replace(self.keys[1],key_id="key-c",authority_id="rev-c"))
        registry=RegistrySnapshot(orgs,reviewers,keys)
        r=self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-c","org-a","key-c","n2")),registry)
        self.assertFalse(r.accepted)
    def test_wrong_package_rejected(self):
        r=self.assess((replace(self.receipt("rev-a","org-a","key-a","n1"),package_sha256=h("other")),
                       self.receipt("rev-b","org-b","key-b","n2")))
        self.assertFalse(r.accepted)
    def test_wrong_problem_rejected(self):
        r=self.assess((replace(self.receipt("rev-a","org-a","key-a","n1"),problem_id=OPEN_PROBLEM_IDS[1]),
                       self.receipt("rev-b","org-b","key-b","n2")))
        self.assertFalse(r.accepted)
    def test_invalid_signature_rejected(self):
        r=self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),verifier=lambda *a:False)
        self.assertFalse(r.accepted)
    def test_replay_rejected(self):
        r=self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),consume=lambda *a:False)
        self.assertFalse(r.accepted)
    def test_reject_decision_not_counted(self):
        r=self.assess((self.receipt("rev-a","org-a","key-a","n1","REJECT"),
                       self.receipt("rev-b","org-b","key-b","n2")))
        self.assertFalse(r.accepted)
    def test_unqualified_reviewer_rejected(self):
        registry=replace(self.registry,reviewers=(replace(self.reviewers[0],qualified=False),self.reviewers[1]))
        r=self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry)
        self.assertFalse(r.accepted)
    def test_suspended_reviewer_rejected(self):
        registry=replace(self.registry,reviewers=(replace(self.reviewers[0],suspended=True),self.reviewers[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_inactive_organization_rejected(self):
        registry=replace(self.registry,organizations=(replace(self.orgs[0],active=False),self.orgs[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_non_independent_organization_rejected(self):
        registry=replace(self.registry,organizations=(replace(self.orgs[0],independent=False),self.orgs[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_revoked_key_rejected(self):
        registry=replace(self.registry,keys=(replace(self.keys[0],status="REVOKED"),self.keys[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_wrong_key_owner_rejected(self):
        registry=replace(self.registry,keys=(replace(self.keys[0],authority_id="rev-b"),self.keys[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_scope_mismatch_rejected(self):
        r=self.assess((replace(self.receipt("rev-a","org-a","key-a","n1"),scope="ADVERSARIAL_REVIEW"),
                       self.receipt("rev-b","org-b","key-b","n2")))
        self.assertFalse(r.accepted)
    def test_expired_reviewer_qualification_rejected(self):
        registry=replace(self.registry,reviewers=(replace(self.reviewers[0],valid_until_utc="2026-12-01T00:00:00Z"),self.reviewers[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_expired_key_rejected(self):
        registry=replace(self.registry,keys=(replace(self.keys[0],valid_until_utc="2026-12-01T00:00:00Z"),self.keys[1]))
        self.assertFalse(self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")),registry).accepted)
    def test_duplicate_reviewer_rejected(self):
        a=self.receipt("rev-a","org-a","key-a","n1")
        self.assertFalse(self.assess((a,replace(a,receipt_id="receipt-a2",nonce="n2"))).accepted)
    def test_duplicate_receipt_rejected(self):
        a=self.receipt("rev-a","org-a","key-a","n1")
        self.assertFalse(self.assess((a,a)).accepted)
    def test_bad_registry_duplicate_id_rejected(self):
        registry=RegistrySnapshot(self.orgs,self.reviewers,(self.keys[0],self.keys[0]))
        with self.assertRaises(ValueError): registry.validate()
    def test_missing_organization_rejected(self):
        registry=RegistrySnapshot((self.orgs[0],),self.reviewers,self.keys)
        with self.assertRaises(ValueError): registry.validate()
    def test_registry_event_digest(self):
        event=create_registry_event(event_id="evt-1",sequence=1,event_type="ORGANIZATION_REGISTERED",
            subject_id="org-a",payload={"name":"Institute A"},previous_event_sha256="0"*64,
            occurred_at_utc=self.now)
        event.validate(); self.assertEqual(len(event.event_sha256),64)
    def test_registry_event_tamper_detected(self):
        event=create_registry_event(event_id="evt-1",sequence=1,event_type="ORGANIZATION_REGISTERED",
            subject_id="org-a",payload={"name":"Institute A"},previous_event_sha256="0"*64,
            occurred_at_utc=self.now)
        with self.assertRaises(ValueError): replace(event,payload_sha256=h("tampered")).validate()
    def test_registry_backend_atomic_conflict(self):
        class Backend(RegistryBackend):
            def append_event(self,event,expected_head_sha256): return expected_head_sha256=="0"*64
        event=create_registry_event(event_id="evt-1",sequence=1,event_type="ORGANIZATION_REGISTERED",
            subject_id="org-a",payload={"name":"A"},previous_event_sha256="0"*64,occurred_at_utc=self.now)
        self.assertTrue(append_registry_event(Backend(),event,"0"*64))
        self.assertFalse(append_registry_event(Backend(),event,h("stale")))
    def test_backend_failure_blocks(self):
        class Backend(RegistryBackend):
            def append_event(self,event,expected_head_sha256): raise RuntimeError("offline")
        event=create_registry_event(event_id="evt-1",sequence=1,event_type="ORGANIZATION_REGISTERED",
            subject_id="org-a",payload={"name":"A"},previous_event_sha256="0"*64,occurred_at_utc=self.now)
        self.assertFalse(append_registry_event(Backend(),event,"0"*64))
    def test_replacement_key_reference_checked(self):
        key=replace(self.keys[0],replaces_key_id="unknown")
        with self.assertRaises(ValueError): RegistrySnapshot(self.orgs,self.reviewers,(key,self.keys[1])).validate()
    def test_base64_signature_encoding_accepted(self):
        from dataclasses import replace
        receipt=replace(self.receipt("rev-a","org-a","key-a","n1"),signature="abc+/==")
        receipt.validate()
    def test_registry_adapter_returns_gateway_authority(self):
        lookup=make_milestone_207_authority_lookup(self.registry,now_utc=self.now)
        authority=lookup("rev-a")
        self.assertEqual(authority.organization_id,"org-a")
        self.assertEqual(authority.key_id,"key-a")
        self.assertTrue(authority.qualified)
    def test_registry_adapter_rejects_unknown_reviewer(self):
        lookup=make_milestone_207_authority_lookup(self.registry,now_utc=self.now)
        self.assertIsNone(lookup("unknown"))
    def test_event_previous_head_mismatch_rejected(self):
        class Backend(RegistryBackend):
            def append_event(self,event,expected_head_sha256): return True
        event=create_registry_event(event_id="evt-2",sequence=2,event_type="KEY_ROTATED",
            subject_id="rev-a",payload={"key":"key-a"},previous_event_sha256=h("other"),
            occurred_at_utc=self.now)
        self.assertFalse(append_registry_event(Backend(),event,h("head")))
    def test_proof_state_invariants(self):
        r=self.assess((self.receipt("rev-a","org-a","key-a","n1"),
                       self.receipt("rev-b","org-b","key-b","n2")))
        self.assertEqual(r.proof_validity,"NOT_VERIFIED")
        self.assertEqual(r.theorem_resolution,"NOT_ASSESSED")
        self.assertFalse(r.claim_state_mutated)

if __name__=="__main__": unittest.main()
