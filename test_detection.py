import tempfile, unittest, os
from detection import Detector

T='2026-01-01T00:00:00Z'
U='2026-02-01T00:00:00Z'
V='2026-03-01T00:00:00Z'
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=os.path.join(self.tmp.name,'db')
        self.d=Detector(self.path)
        self.d.r.store.append('A','old',T,T)
        self.d.r.store.append('B','dependent',T,T,dependencies=['A'])
    def tearDown(self): self.d.close(); self.tmp.cleanup()
    def test_initial(self): self.assertEqual(self.d.scan(V,V),[])
    def test_change(self):
        self.d.r.store.append('A','new',T,U)
        self.assertEqual(len(self.d.scan(V,V)),1)
        self.assertTrue(self.d.r.pending('B'))
    def test_repeat(self):
        self.d.r.store.append('A','new',T,U)
        self.d.scan(V,V); self.assertEqual(self.d.scan(V,V),[])
        self.assertEqual(len(self.d.r.items()),2)
    def test_asof(self):
        self.d.r.store.append('A','new',T,U)
        self.assertEqual(self.d.scan(V,T),[])
    def test_conflict(self):
        self.assertEqual(self.d.conflicts(V,V,{'A':('x',True),'B':('x',False)}),[{'scope':'x','positive':['A'],'negative':['B']}])
    def test_scopes(self):
        self.assertEqual(self.d.conflicts(V,V,{'A':('x',True),'B':('y',False)}),[])
    def test_invalid_polarity(self):
        with self.assertRaises(ValueError): self.d.conflicts(V,V,{'A':('x',1)})
    def test_recovery(self):
        self.d.r.store.append('A','new',T,U)
        self.d.scan(V,V)
        with self.d.db: self.d.db.execute('UPDATE detected_changes SET dispatched=0')
        self.assertEqual(len(self.d.dispatch()),1)
        self.assertEqual(len(self.d.r.items()),2)
    def test_reordering(self):
        self.d.r.store.append('C','same',T,T,dependencies=['A','B'])
        self.d.r.store.append('C','same',T,U,dependencies=['B','A'])
        self.assertEqual(self.d.scan(V,V),[])
    def test_restart(self):
        self.d.r.store.append('A','new',T,U)
        self.d.scan(V,V)
        other=Detector(self.path)
        try: self.assertEqual(other.scan(V,V),[])
        finally: other.close()
if __name__=='__main__': unittest.main()
