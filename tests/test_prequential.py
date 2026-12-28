"""End-to-end time leakage regression with a synthetic fixture, not benchmark metrics."""
import unittest
import numpy as np
import pandas as pd
from loadlens_pro.train import run_series
from loadlens_pro.method import boundaries

class PrequentialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        n=1600;idx=pd.date_range("2016-01-01",periods=n,freq="h");rng=np.random.default_rng(70)
        y=500+150*np.sin(np.arange(n)*2*np.pi/24)+rng.normal(0,45,n)
        y[1220:1250]=np.nan
        cls.s=pd.Series(y,index=idx)
        cls.r,_=run_series("synthetic_test",cls.s)
        changed=cls.s.copy();cls.cut=boundaries(n)[2]+173;changed.iloc[cls.cut:]=changed.iloc[cls.cut:]*5+123
        cls.g,_=run_series("synthetic_test",changed)
    def test_actual_count_kept(self):
        self.assertEqual(self.r["point"]["Fixed ML"]["n"],int(self.s.iloc[1200:].notna().sum()))
        self.assertEqual(len(self.r["rows"]),400);self.assertEqual(len(self.r["periods"]),4)
    def test_peak_train_validation_only(self):
        self.assertAlmostEqual(self.r["peak_threshold_wh"],self.s.iloc[168:1040].quantile(.9))
        self.assertEqual(self.r["peak_threshold_wh"],self.g["peak_threshold_wh"])
    def test_no_change_preboundary_predictions(self):
        # Include changed target hour itself; its point, bands and routing choices must precede reveal.
        n=self.cut-1200+1
        for a,b in zip(self.r["rows"][:n],self.g["rows"][:n]):
            self.assertEqual(a["points"],b["points"])
            self.assertEqual(a["intervals"],b["intervals"])
            self.assertEqual(a["choice"],b["choice"])
        # After the cutoff actuals have changed, so this is not a vacuous equality.
        self.assertNotEqual(self.r["rows"][n-1]["actual"],self.g["rows"][n-1]["actual"])
    def test_refit_windows_stop_before_origin(self):
        for r in self.r["refits"]:
            if r["status"]=="refit":
                self.assertLess(r["last_training_slot"],r["origin"])
        old=[r for r in self.r["refits"] if r["origin"]<=self.s.index[self.cut].isoformat()]
        new=[r for r in self.g["refits"] if r["origin"]<=self.s.index[self.cut].isoformat()]
        self.assertEqual(old,new)
    def test_calibration_unchanged(self):
        self.assertEqual(self.r["calibration"],self.g["calibration"])
    def test_quantile_intervals_ordered(self):
        for r in self.r["rows"]:
            for lo,hi in r["intervals"].values():self.assertGreaterEqual(lo,0);self.assertGreaterEqual(hi,lo)
    def test_all_strategies_same_label_counts(self):
        self.assertEqual(len({x["n"] for x in self.r["point"].values()}),1)
    def test_faults_count_same_original_targets(self):
        for k in ("Missing input blocks","Positive noise"):self.assertEqual(self.r["faults"][k]["fixed"]["n"],self.r["point"]["Fixed ML"]["n"])

if __name__=="__main__":unittest.main()
