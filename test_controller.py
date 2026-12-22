import unittest, tempfile, os
from controller import Controller
from reproduction import Reproduction

class TestController(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=os.path.join(self.tmp.name,'db.sqlite'); self.c=Controller(self.path)
        self.c.register('A','1','author','home',('evidence',))
    def tearDown(self): self.c.close(); self.tmp.cleanup()
    def rep(self, **kw):
        d=dict(claim_id='A',version='1',researcher='other',institution='external',evidence=('artifact',),protocol='protocol',result='MATCH'); d.update(kw); return Reproduction(**d)
    def test_no_reproduction(self): self.assertFalse(self.c.accept('A','1').accepted)
    def test_accept(self): self.c.reproduce(self.rep()); self.assertTrue(self.c.accept('A','1').accepted)
    def test_pending(self):
        self.c.reproduce(self.rep()); self.c.queue('task','A','1'); self.assertFalse(self.c.accepted_now('A','1')); self.c.resolve('task'); self.assertTrue(self.c.accepted_now('A','1'))
    def test_restart(self):
        self.c.reproduce(self.rep()); self.c.accept('A','1'); self.c.close(); self.c=Controller(self.path); self.assertTrue(self.c.accepted_now('A','1')); self.assertEqual(len(self.c.history('A','1')),1)
    def test_version(self):
        self.c.reproduce(self.rep()); self.c.register('A','2','author','home',('new',)); self.assertFalse(self.c.accepted_now('A','2'))
    def test_same_institution(self): self.c.reproduce(self.rep(institution='home')); self.assertFalse(self.c.accepted_now('A','1'))
    def test_threshold(self):
        self.c.reproduce(self.rep()); self.c.reproduce(self.rep()); self.c.close(); self.c=Controller(self.path,2); self.assertFalse(self.c.accepted_now('A','1'))
    def test_missing(self):
        with self.assertRaises(KeyError): self.c.accept('B','1')
    def test_audit(self):
        self.c.accept('A','1'); self.c.reproduce(self.rep()); self.c.accept('A','1'); self.assertEqual([r[1] for r in self.c.history('A','1')],[0,1])
    def test_empty_evidence(self):
        self.c.register('B','1','author','home',()); self.c.reproduce(self.rep(claim_id='B')); self.assertFalse(self.c.accepted_now('B','1'))
if __name__=='__main__': unittest.main()
