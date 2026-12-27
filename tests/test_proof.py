import copy
import unittest
from pathlib import Path
from proof import *

class ProofTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]/"examples"
        self.c,_=read(root/"contract.json")
        self.r,_=read(root/"reference.json")
        self.t,_=read(root/"target.json")
    def test_demo(self):
        result=run(self.c,self.r,self.t)
        self.assertEqual(result["counts"],{"match":2,"mismatch":1,"not_comparable":3})
        self.assertFalse(result["all_cases_pass"])
    def test_mismatched_start(self):
        t=copy.deepcopy(self.t)
        t["rule-on"]["baseline_id"]="different"
        self.assertEqual(compare(self.c[2],self.r["rule-on"],t["rule-on"])["status"],"not_comparable")
    def test_missing_output(self):
        t=dict(self.t["rule-on"],rows=[])
        self.assertEqual(compare(self.c[2],self.r["rule-on"],t)["status"],"mismatch")
    def test_unexpected_output_for_negative(self):
        t=dict(self.t["rule-off"],rows=self.r["rule-on"]["rows"])
        self.assertEqual(compare(self.c[1],self.r["rule-off"],t)["status"],"mismatch")
    def test_missing_field(self):
        t=dict(self.t["rule-on"],rows=[{"id":"a","result":"selected"}])
        self.assertEqual(compare(self.c[2],self.r["rule-on"],t)["status"],"not_comparable")
    def test_types(self):
        t=copy.deepcopy(self.t["rule-on"])
        t["rows"][0]["quantity"]="3"
        self.assertEqual(compare(self.c[2],self.r["rule-on"],t)["status"],"mismatch")
    def test_incomplete_evidence(self):
        t=dict(self.t["rule-on"],run_id="")
        self.assertEqual(compare(self.c[2],self.r["rule-on"],t)["status"],"not_comparable")
    def test_strict_scope(self):
        with self.assertRaises(ValueError):run(self.c,self.r,dict(self.t,unknown={}))
    def test_positive(self):
        self.assertTrue(run([self.c[2]],{"rule-on":self.r["rule-on"]},{"rule-on":self.t["rule-on"]})["all_cases_pass"])
if __name__=="__main__":unittest.main()
