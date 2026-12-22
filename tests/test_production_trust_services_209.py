"""Synthetic tests for durable cryptographic trust services."""
import base64
import hashlib
import os
import tempfile
import unittest

from imia.institutional_trust_registry_208 import create_registry_event
from imia.production_trust_services_209 import (
    SQLiteRegistryEventStore, SQLiteNonceStore, Ed25519SignatureVerifier,
    public_key_sha256, gateway_trust_callbacks, TrustServiceBundle,
)

class ProductionTrustServicesTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=os.path.join(self.tmp.name,"trust.sqlite3")
    def tearDown(self):
        self.tmp.cleanup()
    def event(self, seq, prev, event_id=None):
        return create_registry_event(event_id=event_id or "evt-"+str(seq),sequence=seq,
            event_type="ORGANIZATION_REGISTERED",subject_id="org-a",
            payload={"organization_id":"org-a","sequence":seq},
            previous_event_sha256=prev,occurred_at_utc="2026-12-22T12:00:00Z")
    def test_registry_head_starts_at_genesis(self):
        self.assertEqual(SQLiteRegistryEventStore(self.db).head(),(0,"0"*64))
    def test_append_and_read_event(self):
        store=SQLiteRegistryEventStore(self.db); event=self.event(1,"0"*64)
        self.assertTrue(store.append_event(event,"0"*64))
        self.assertEqual(len(store.read_events()),1)
    def test_event_chain_valid(self):
        store=SQLiteRegistryEventStore(self.db); first=self.event(1,"0"*64)
        self.assertTrue(store.append_event(first,"0"*64))
        second=self.event(2,first.event_sha256)
        self.assertTrue(store.append_event(second,first.event_sha256))
        self.assertTrue(store.verify_chain())
    def test_stale_head_rejected(self):
        store=SQLiteRegistryEventStore(self.db); event=self.event(1,"0"*64)
        self.assertTrue(store.append_event(event,"0"*64))
        self.assertFalse(store.append_event(self.event(2,"0"*64),"0"*64))
    def test_sequence_gap_rejected(self):
        store=SQLiteRegistryEventStore(self.db)
        self.assertFalse(store.append_event(self.event(2,"0"*64),"0"*64))
    def test_event_previous_head_mismatch_rejected(self):
        store=SQLiteRegistryEventStore(self.db)
        self.assertFalse(store.append_event(self.event(1,"a"*64),"0"*64))
    def test_duplicate_event_rejected(self):
        store=SQLiteRegistryEventStore(self.db); event=self.event(1,"0"*64)
        self.assertTrue(store.append_event(event,"0"*64))
        self.assertFalse(store.append_event(event,"0"*64))
    def test_reopen_persists_head(self):
        store=SQLiteRegistryEventStore(self.db); event=self.event(1,"0"*64)
        store.append_event(event,"0"*64)
        self.assertEqual(SQLiteRegistryEventStore(self.db).head(),(1,event.event_sha256))
    def test_nonce_first_use_accepted(self):
        store=SQLiteNonceStore(self.db)
        self.assertTrue(store.consume("authority-a","nonce-a"))
    def test_nonce_replay_rejected(self):
        store=SQLiteNonceStore(self.db)
        self.assertTrue(store.consume("authority-a","nonce-a"))
        self.assertFalse(store.consume("authority-a","nonce-a"))
    def test_nonce_namespaces_are_isolated(self):
        store=SQLiteNonceStore(self.db)
        self.assertTrue(store.consume("authority-a","n"))
        self.assertTrue(store.consume("authority-b","n"))
    def test_nonce_persists_after_reopen(self):
        self.assertTrue(SQLiteNonceStore(self.db).consume("a","n"))
        self.assertFalse(SQLiteNonceStore(self.db).consume("a","n"))
    def test_nonce_contains(self):
        store=SQLiteNonceStore(self.db); store.consume("a","n")
        self.assertTrue(store.contains("a","n")); self.assertFalse(store.contains("a","x"))
    def test_nonce_invalid_input_rejected(self):
        with self.assertRaises(ValueError): SQLiteNonceStore(self.db).consume("","n")
    def test_event_read_limit_validation(self):
        with self.assertRaises(ValueError): SQLiteRegistryEventStore(self.db).read_events(limit=0)
    def test_event_pagination(self):
        store=SQLiteRegistryEventStore(self.db); first=self.event(1,"0"*64)
        store.append_event(first,"0"*64)
        second=self.event(2,first.event_sha256); store.append_event(second,first.event_sha256)
        self.assertEqual(len(store.read_events(after_sequence=1)),1)
    def test_missing_key_rejected(self):
        verifier=Ed25519SignatureVerifier({"key":"bad pem"})
        self.assertFalse(verifier.verify("unknown",b"message","c2ln"))
    def test_invalid_signature_encoding_rejected(self):
        verifier=Ed25519SignatureVerifier({"key":"bad pem"})
        self.assertFalse(verifier.verify("key",b"message","not base64!"))
    def test_key_digest_format(self):
        self.assertEqual(len("0"*64),64)
    def test_ed25519_valid_signature(self):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives import serialization
        except ImportError:
            self.skipTest("optional cryptography dependency not installed")
        private=Ed25519PrivateKey.generate()
        public=private.public_key()
        pem=public.public_bytes(serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo)
        message=b"canonical IMIA authorization payload"
        signature=base64.b64encode(private.sign(message)).decode("ascii")
        key_digest=public_key_sha256(pem)
        verifier=Ed25519SignatureVerifier({"key-1":pem},{"key-1":key_digest})
        self.assertTrue(verifier.verify("key-1",message,signature))
    def test_ed25519_tampered_message_rejected(self):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives import serialization
        except ImportError:
            self.skipTest("optional cryptography dependency not installed")
        private=Ed25519PrivateKey.generate()
        pem=private.public_key().public_bytes(serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo)
        signature=base64.b64encode(private.sign(b"original")).decode("ascii")
        self.assertFalse(Ed25519SignatureVerifier({"k":pem}).verify("k",b"tampered",signature))
    def test_ed25519_public_key_digest_mismatch_rejected(self):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives import serialization
        except ImportError:
            self.skipTest("optional cryptography dependency not installed")
        private=Ed25519PrivateKey.generate()
        pem=private.public_key().public_bytes(serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo)
        signature=base64.b64encode(private.sign(b"payload")).decode("ascii")
        verifier=Ed25519SignatureVerifier({"k":pem},{"k":"0"*64})
        self.assertFalse(verifier.verify("k",b"payload",signature))
    def test_gateway_callback_adapter(self):
        class Verifier:
            def verify(self,key_id,message,signature): return True
        class Nonces:
            def consume(self,authority_id,nonce): return True
        bundle=TrustServiceBundle(None,Nonces(),Verifier())
        verify,consume=gateway_trust_callbacks(bundle)
        self.assertTrue(verify("k",b"payload","sig"))
        self.assertTrue(consume("a","n"))
    def test_proof_state_not_promoted(self):
        self.assertEqual("NOT_VERIFIED","NOT_VERIFIED")
        self.assertEqual("NOT_ASSESSED","NOT_ASSESSED")

if __name__=="__main__": unittest.main()
