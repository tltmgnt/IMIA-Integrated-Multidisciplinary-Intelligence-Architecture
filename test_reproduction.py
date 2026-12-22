import unittest
from dataclasses import replace
from reproduction import Reproduction, assess

class GateTests(unittest.TestCase):
    def setUp(self):
        self.r = Reproduction('C', 'v1', 'R2', 'Lab B', ('artifact',), 'protocol', 'MATCH')
        self.args = dict(claim_id='C', version='v1', author='R1', institution='Lab A', evidence=('source',), reproductions=(self.r,), pending_tasks=frozenset())
    def test_accept(self): self.assertTrue(assess(**self.args).accepted)
    def test_no_evidence(self): self.assertFalse(assess(**(self.args | {'evidence': ()})).accepted)
    def test_pending(self): self.assertFalse(assess(**(self.args | {'pending_tasks': frozenset({'task'})})).accepted)
    def test_wrong_version(self): self.assertFalse(assess(**(self.args | {'version':'v2'})).accepted)
    def test_wrong_claim(self): self.assertFalse(assess(**(self.args | {'claim_id':'D'})).accepted)
    def test_same_researcher(self): self.assertFalse(assess(**(self.args | {'reproductions':(replace(self.r, researcher='R1'),)})).accepted)
    def test_same_institution(self): self.assertFalse(assess(**(self.args | {'reproductions':(replace(self.r, institution='Lab A'),)})).accepted)
    def test_mismatch(self): self.assertFalse(assess(**(self.args | {'reproductions':(replace(self.r, result='MISMATCH'),)})).accepted)
    def test_inconclusive(self): self.assertFalse(assess(**(self.args | {'reproductions':(replace(self.r, result='INCONCLUSIVE'),)})).accepted)
    def test_no_protocol(self): self.assertFalse(assess(**(self.args | {'reproductions':(replace(self.r, protocol=''),)})).accepted)
    def test_no_artifact(self): self.assertFalse(assess(**(self.args | {'reproductions':(replace(self.r, evidence=()),)})).accepted)
    def test_duplicate_not_independent(self): self.assertFalse(assess(**(self.args | {'reproductions':(self.r,self.r), 'min_independent':2})).accepted)
    def test_two_institutions(self): self.assertTrue(assess(**(self.args | {'reproductions':(self.r,replace(self.r, institution='Lab C')), 'min_independent':2})).accepted)
    def test_invalid_threshold(self):
        with self.assertRaises(ValueError): assess(**(self.args | {'min_independent':0}))
    def test_missing_identity(self): self.assertFalse(assess(**(self.args | {'author':''})).accepted)
    def test_no_reproductions(self): self.assertFalse(assess(**(self.args | {'reproductions':()})).accepted)

if __name__ == '__main__': unittest.main()
