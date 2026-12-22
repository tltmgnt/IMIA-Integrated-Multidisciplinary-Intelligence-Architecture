import unittest
from gate import Gate

class GateTests(unittest.TestCase):
    def setUp(self):
        self.g = Gate(':memory:')
    def tearDown(self):
        self.g.close()
    def move(self, state, evidence=(), version='v1'):
        return self.g.transition('C',version,state,'reviewer','reason',evidence)
    def test_no_skipping(self):
        with self.assertRaises(ValueError): self.move('SUPPORTED',['e'])
        self.move('PROPOSED')
        with self.assertRaises(ValueError): self.move('REPRODUCED',['e'])
    def test_evidence_and_replay(self):
        self.move('PROPOSED'); self.move('UNDER_REVIEW')
        with self.assertRaises(ValueError): self.move('SUPPORTED')
        self.move('SUPPORTED',['e1'])
        self.move('REPRODUCED',['e2'])
        self.assertEqual(len(self.g.history('C','v1')),4)
    def test_version_isolation(self):
        self.move('PROPOSED')
        self.assertEqual(self.g.history('C','v2'),[])
        with self.assertRaises(ValueError): self.move('UNDER_REVIEW',version='v2')
    def test_reopen(self):
        self.move('PROPOSED'); self.move('UNDER_REVIEW'); self.move('REJECTED'); self.move('UNDER_REVIEW')
        self.assertEqual(self.g.history('C','v1')[-1]['state'],'UNDER_REVIEW')
    def test_missing_reviewer(self):
        with self.assertRaises(ValueError): self.g.transition('C','v1','PROPOSED','','reason')

if __name__ == '__main__': unittest.main()
