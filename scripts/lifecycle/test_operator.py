"""Local failure injection against the actual deploy-branch operator module."""
import os,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(os.environ["GITOPS_CHECKOUT"])/"k8s/overlays/gcp-harbor"))
os.environ["RELEASE_KEY"]="synthetic-key-no-cloud-access"
import release_operator as op
from fastapi import HTTPException
import trainer as tr

class Reconcile(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        for obj,k,v in ((tr,"ROOT",root),(op,"P",root/"pending.json")):
            swap=patch.object(obj,k,v)
            swap.start()
            self.addCleanup(swap.stop)
        tr.save(op.P,dict(id="one",tier="basic",previous="1",version="2",status="queued",digest=None))
        self.cmd=dict(id="one",workflow="12")
    def step(self,action,**extra):
        return op.step(dict(self.cmd,action=action,**extra))
    def test_recovery_or_halt(self):
        self.assertEqual(self.step("claim")["status"],"building")
        self.step("publish",digest="sha256:"+"b"*64)
        self.assertEqual(self.step("claim")["status"],"published")
        self.step("revision",revision="a"*40)
        self.step("check")
        import time
        initial=time.time()
        with patch.object(op,"verify",return_value=False):
            with patch.object(op.time,"time",return_value=initial+501):
                self.assertEqual(self.step("check")["status"],"recovering")
                self.step("revision",revision="b"*40)
            with patch.object(op.time,"time",return_value=initial+1000):
                self.assertEqual(self.step("check")["status"],"halted")
                self.assertEqual(self.step("claim")["status"],"halted")
    def test_recovered_release_is_not_success(self):
        self.step("claim")
        tr.save(op.P,dict(tr.read(op.P),status="recovering",revision="c"*40,since=0))
        with patch.object(op,"verify",return_value=True):
            self.assertEqual(self.step("check")["status"],"failed")
        self.assertFalse(op.P.exists())
        self.assertTrue((tr.ROOT/"event-one.json").exists())
    def test_unsigned_and_mismatched_claim(self):
        with self.assertRaises(HTTPException):
            op.advance({},"invalid")
        self.step("claim")
        with self.assertRaises(HTTPException):
            self.step("publish",id="different",digest="sha256:"+"d"*64)
    def test_no_alias_for_stale_revision(self):
        tr.save(tr.ROOT/"v2.json",dict(label="single-50k-v2"))
        with patch.object(op,"resource",return_value=dict(status=dict(sync=dict(revision="old")))),patch.object(tr,"ml") as ml:
            self.assertFalse(op.verify(dict(tr.read(op.P),revision="new")))
            ml.assert_not_called()
    def test_both_metrics_must_pass(self):
        ref=dict(accuracy=.8,macro_f1=.5)
        self.assertFalse(tr.passes(dict(accuracy=.78,macro_f1=.8),ref))
        self.assertFalse(tr.passes(dict(accuracy=.81,macro_f1=.48),ref))
        self.assertTrue(tr.passes(dict(accuracy=.8,macro_f1=.49),ref))

if __name__=="__main__": unittest.main()
