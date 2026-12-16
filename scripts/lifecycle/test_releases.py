from pathlib import Path
import unittest,os
from drain import patch
from select_policy import select

class GateTests(unittest.TestCase):
    def test_minimize_traffic_before_breaking_ties(self):
        rows=[dict(threshold=i/100,accuracy=.65,macro_f1_8=.4,vip_rate=i/100) for i in range(101)]
        for i in [55,56,95]:
            rows[i].update(accuracy=.80,macro_f1_8=.5)
        rows[56].update(vip_rate=.55,macro_f1_8=.51)
        self.assertEqual(select(rows),rows[56])
        rows[56]["accuracy"]=.789
        self.assertEqual(select(rows),rows[55])
        rows[55]["macro_f1_8"]=.48
        self.assertEqual(select(rows),rows[95])

    def test_promote_then_restore_per_tier(self):
        overlay=Path(os.environ["GITOPS_CHECKOUT"])/"k8s/overlays/gcp-harbor/kustomization.yaml"
        text=overlay.read_text()
        old="sha256:12001bc9bddb0dc345ea5ac9cac3192cd6c8a6ca746c9f90e33433d26ea3541a"
        new="sha256:"+"b"*64
        for tier in ("basic","pro","vip"):
            changed=patch(text,tier,old,new)
            self.assertEqual(changed.count(new),1)
            self.assertEqual(patch(changed,tier,old,new),changed)
            self.assertEqual(patch(changed,tier,new,old),text)
            with self.assertRaises(ValueError): patch(changed,tier,old,"sha256:"+"a"*64)

if __name__=="__main__": unittest.main()
