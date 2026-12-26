from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from imia.irrl_recovery_lease import IRRLRecoveryLease, RecoveryLeaseError


class IRRLRecoveryLeaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "shared.sqlite"

    def test_only_one_worker_acquires_live_lease(self):
        first = IRRLRecoveryLease(self.database, owner_id="worker-a")
        second = IRRLRecoveryLease(self.database, owner_id="worker-b")
        self.assertEqual(first.acquire(), 1)
        with self.assertRaises(RecoveryLeaseError):
            second.acquire()
        self.assertTrue(first.release())
        self.assertEqual(second.acquire(), 2)

    def test_expired_lease_issues_higher_fencing_token(self):
        first = IRRLRecoveryLease(self.database, owner_id="worker-a", ttl_seconds=0.02)
        second = IRRLRecoveryLease(self.database, owner_id="worker-b", ttl_seconds=1)
        self.assertEqual(first.acquire(), 1)
        time.sleep(0.04)
        self.assertEqual(second.acquire(), 2)
        with self.assertRaises(RecoveryLeaseError):
            first.assert_current()
        self.assertFalse(first.release())
        second.assert_current()

    def test_renewal_extends_only_current_lease(self):
        lease = IRRLRecoveryLease(self.database, ttl_seconds=1)
        lease.acquire()
        self.assertGreater(lease.renew(), time.time())
        lease.assert_current()

    def test_stale_owner_cannot_renew_or_release_successor(self):
        old = IRRLRecoveryLease(self.database, owner_id="old", ttl_seconds=0.02)
        new = IRRLRecoveryLease(self.database, owner_id="new", ttl_seconds=1)
        old.acquire()
        time.sleep(0.04)
        new.acquire()
        with self.assertRaises(RecoveryLeaseError):
            old.renew()
        self.assertFalse(old.release())
        new.assert_current()


if __name__ == "__main__":
    unittest.main()
