import tempfile, unittest, os
from revalidation import Revalidation

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=os.path.join(self.tmp.name,'db')
        self.r=Revalidation(self.path)
        for c,deps in [('A',()),('B',('A',)),('C',('B',)),('D',('A','C'))]:
            self.r.store.append(c,c,'2026-01-01T00:00:00Z','2026-01-01T00:00:00Z',dependencies=deps)
        self.t='2026-02-01T00:00:00Z'
    def tearDown(self): self.r.close(); self.tmp.cleanup()
    def enqueue(self): return self.r.enqueue('e','A',self.t,self.t,'changed')
    def test_propagation(self): self.assertEqual([x['claim'] for x in self.enqueue()],list('ABCD'))
    def test_idempotence(self): self.assertEqual(self.enqueue(),self.enqueue())
    def test_conflict(self):
        self.enqueue()
        with self.assertRaises(ValueError): self.r.enqueue('e','B',self.t,self.t,'changed')
    def test_persistence(self):
        self.enqueue(); other=Revalidation(self.path)
        try: self.assertTrue(other.pending('C'))
        finally: other.close()
    def test_cycle(self):
        self.r.store.append('A','cycle',self.t,self.t,dependencies=('C',))
        self.assertEqual(len(self.enqueue()),4)
    def test_review_required(self):
        self.enqueue()
        with self.assertRaises(ValueError): self.r.resolve('e','A','1',1)
    def test_fresh_review(self):
        g=self.r.gate
        for s in ['PROPOSED','UNDER_REVIEW','SUPPORTED']: g.transition('A','1',s,'reviewer','reason',['evidence'])
        seq=g.history('A','1')[-1]['seq']; self.enqueue()
        with self.assertRaises(ValueError): self.r.resolve('e','A','1',seq)
        g.transition('A','1','UNDER_REVIEW','reviewer','recheck')
        g.transition('A','1','SUPPORTED','reviewer','recheck',['new evidence'])
        self.r.resolve('e','A','1',g.history('A','1')[-1]['seq'])
        self.assertFalse(self.r.pending('A')); self.assertTrue(self.r.pending('B'))
    def test_multiple_events(self):
        self.enqueue(); self.r.enqueue('e2','A',self.t,self.t,'another change')
        self.assertEqual(len(self.r.items()),8)
    def test_unrelated(self):
        self.enqueue(); self.assertFalse(self.r.pending('Z'))
    def test_invalid_time(self):
        with self.assertRaises(ValueError): self.r.enqueue('e','A','bad',self.t,'reason')
        self.assertEqual(self.r.items(),[])
