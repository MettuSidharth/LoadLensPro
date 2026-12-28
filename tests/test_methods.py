import unittest
import numpy as np
import pandas as pd
from loadlens_pro.data import strict_hourly,minute_kw_to_wh
from loadlens_pro.method import (features,boundaries,baseline_predictions,hour_medians,missing_gate,finite_rank,
 OnlineRouter,ResidualCorrector,RollingRadius,DriftMonitor,drift_challenge,drift_threshold,
 point_metrics,interval_metrics,peak_metrics)

class DataTest(unittest.TestCase):
    def fixture(self,n=120):
        return pd.date_range("2008-01-01",periods=n,freq="min")
    def test_exact_kw_to_wh(self):
        h,m=strict_hourly(self.fixture(),minute_kw_to_wh([1.]*60+[2.]*60),1)
        np.testing.assert_allclose(h.to_numpy(),[1000,2000]);self.assertEqual(m["valid_hours"],2)
    def test_appliance_wh_sum(self):
        ts=pd.date_range("2016-01-01",periods=6,freq="10min")
        h,m=strict_hourly(ts,[10,20,30,40,50,60],10);self.assertEqual(h.iloc[0],210)
    def test_missing_meter_gap(self):
        x=np.ones(120);x[5]=np.nan;h,m=strict_hourly(self.fixture(),x,1)
        self.assertTrue(np.isnan(h.iloc[0]));self.assertEqual(h.iloc[1],60);self.assertEqual(m["missing_hours"],1)
    def test_missing_timestamp_gap(self):
        ts=self.fixture().delete(5);h,m=strict_hourly(ts,np.ones(119),1)
        self.assertTrue(np.isnan(h.iloc[0]));self.assertEqual(h.iloc[1],60)
    def test_full_hour_absent(self):
        ts=self.fixture(180).delete(slice(60,120));h,m=strict_hourly(ts,np.ones(120),1)
        self.assertEqual(len(h),3);self.assertTrue(np.isnan(h.iloc[1]))
    def test_partial_boundary(self):
        ts=self.fixture(120)[1:-1];h,_=strict_hourly(ts,np.ones(118),1);self.assertTrue(h.isna().all())
    def test_duplicate_fails(self):
        with self.assertRaises(ValueError):strict_hourly(self.fixture().insert(0,self.fixture()[0]),np.ones(121),1)
    def test_offgrid_fails(self):
        ts=self.fixture();ts=ts.insert(0,ts[0]+pd.Timedelta(seconds=1))
        with self.assertRaises(ValueError):strict_hourly(ts,np.ones(121),1)
    def test_negative_infinite_invalid(self):
        x=np.ones(120);x[3]=-2;x[90]=np.inf;h,_=strict_hourly(self.fixture(),x,1);self.assertTrue(h.isna().all())
class FeaturesTest(unittest.TestCase):
    def series(self,n=1600):
        return pd.Series(np.arange(n,dtype=float)+1,index=pd.date_range("2016-01-01",periods=n,freq="h"))
    def test_lag_rolling_boundary(self):
        f=features(self.series());self.assertEqual(f.iloc[200].lag_1,200);self.assertEqual(f.iloc[200].median_3,199);self.assertEqual(f.iloc[200].lag_168,33)
    def test_current_future_perturb(self):
        s=self.series();f=features(s);s.iloc[300:]*=999;g=features(s)
        pd.testing.assert_frame_equal(f.iloc[:301],g.iloc[:301])
    def test_calendar_folds(self):
        self.assertEqual(boundaries(1600),(800,1040,1200,[1200,1300,1400,1500,1600]))
    def test_missing_gate(self):
        s=self.series();s.iloc[100:124]=np.nan;g=missing_gate(features(s));self.assertTrue(g[124]);self.assertFalse(g[125])
    def test_gap_not_compacted(self):
        s=self.series().drop(self.series().index[99]);f=features(s);self.assertTrue(np.isnan(f.iloc[100].lag_1))
    def test_persistence_fallback(self):
        s=self.series();m,g=hour_medians(s.iloc[:90]);s.iloc[100:124]=np.nan;f=features(s)
        p=baseline_predictions(s,f,m,g)
        self.assertEqual(p["Persistence"][123],100);self.assertEqual(p["Persistence"][124],m.get(s.index[124].hour,g))
    def test_seven_day_median_no_future(self):
        s=self.series();m,g=hour_medians(s.iloc[:168]);f=features(s);p=baseline_predictions(s,f,m,g)
        self.assertEqual(p["Seven-day hour median"][200],105)
class OnlineTest(unittest.TestCase):
    def test_router_update_order(self):
        r=OnlineRouter(names=("Fixed ML","B"),initial="Fixed ML")
        p={"Fixed ML":1.,"B":10.};self.assertEqual(r.choose(),"Fixed ML")
        r.observe(10,p);self.assertEqual(r.choose(),"B")
    def test_router_missing_does_not_update(self):
        r=OnlineRouter(names=("Fixed ML","B"));r.observe(np.nan,{"Fixed ML":1.,"B":2.});self.assertEqual(r.choose(),"Fixed ML")
    def test_hysteresis(self):
        r=OnlineRouter(names=("Fixed ML","B"))
        r.observe(0,{"Fixed ML":100,"B":96});self.assertEqual(r.choose(),"Fixed ML")
    def test_bias_correction_prior_only(self):
        c=ResidualCorrector();self.assertEqual(c.adjust(10),10);c.observe(30,10);self.assertEqual(c.adjust(10),30)
    def test_calibration_prior_only(self):
        r=RollingRadius([1,2,3],n=3);self.assertEqual(r.radius(),3);r.observe(1000);self.assertEqual(r.radius(),1000)
    def test_conformal_rank(self):
        self.assertEqual(finite_rank([1,2,3,4],.5),3)
    def test_interval_score(self):
        q=interval_metrics([1,5],[0,0],[2,2]);self.assertEqual(q["coverage"],.5);self.assertEqual(q["winkler_wh"],32)
    def test_point_score(self):
        q=point_metrics([10,20],[8,24],2);self.assertEqual(q["mae_wh"],3);self.assertEqual(q["mase"],1.5)
    def test_peak_score(self):
        q=peak_metrics([True,False,True],[True,True,False]);self.assertEqual((q["tp"],q["fp"],q["fn"]),(1,1,1))
    def test_monitor_warmup_and_refractory(self):
        d=DriftMonitor(1.5)
        for _ in range(191):self.assertFalse(d.observe(1)[1])
        self.assertFalse(d.observe(1)[1])
        self.assertTrue(any(d.observe(4)[1] for _ in range(24)))
        hit=0
        for _ in range(24):hit+=d.observe(4)[1]
        self.assertLessEqual(hit,1)
    def test_control_challenge_reproducible(self):
        e=np.linspace(.1,1,240);t=drift_threshold(e)
        x=drift_challenge(e,t);self.assertEqual(x,drift_challenge(e,t));self.assertEqual(x["trials"],40)

if __name__=="__main__":unittest.main()
