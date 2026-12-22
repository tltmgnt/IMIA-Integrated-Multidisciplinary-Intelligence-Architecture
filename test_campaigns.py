import tempfile
import unittest
from pathlib import Path
from controller import Controller
from reproduction import Reproduction
from campaigns import artifact, dossier, summarize, write_report, SLOTS

class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name)
        self.c = Controller(str(self.p/'db.sqlite'))
        self.c.register('c','1','a','i',['proof'])
        self.out = self.p/'output'; self.out.write_text('synthetic fixture')
    def tearDown(self):
        self.c.close(); self.tmp.cleanup()
    def test_missing_reproduction(self):
        d = dossier(self.c,SLOTS[0],'c','1',self.out)
        self.assertFalse(d['accepted']); self.assertEqual(len(summarize([d])['missing']),5)
    def test_accept_and_pending(self):
        self.c.reproduce(Reproduction('c','1','b','j',('e',),'p','MATCH'))
        self.assertTrue(dossier(self.c,SLOTS[0],'c','1',self.out)['accepted'])
        self.c.queue('t','c','1')
        self.assertFalse(dossier(self.c,SLOTS[0],'c','1',self.out)['accepted'])
    def test_invalid_slot(self):
        with self.assertRaises(ValueError): dossier(self.c,'bad','c','1',self.out)
    def test_duplicate_slot(self):
        d = dossier(self.c,SLOTS[0],'c','1',self.out)
        with self.assertRaises(ValueError): summarize([d,d])
    def test_missing_artifact(self):
        with self.assertRaises(FileNotFoundError): dossier(self.c,SLOTS[0],'c','1',self.p/'missing')
    def test_empty_artifact(self):
        self.out.write_text('')
        with self.assertRaises(ValueError): artifact(self.out)
    def test_report(self):
        import json
        dest = self.p/'report.json'; write_report(dest,[])
        self.assertEqual(len(json.loads(dest.read_text())['missing']),6)
    def test_unknown_claim(self):
        with self.assertRaises(KeyError): dossier(self.c,SLOTS[0],'x','1',self.out)
