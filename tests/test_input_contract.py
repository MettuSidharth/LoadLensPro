import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from loadlens_pro.train import run_series

class InputContract(unittest.TestCase):
    def setUp(self):
        self.series=pd.Series(100.0,index=pd.date_range("2020-01-01",periods=1600,freq="h"))
    def check(self,s,expected):
        with patch("loadlens_pro.train.fit_timed") as fit:
            with self.assertRaisesRegex(ValueError,expected):run_series("synthetic_input_contract",s)
            fit.assert_not_called()
    def test_all_train_labels_missing(self):
        s=self.series.copy();s.iloc[168:800]=np.nan
        self.check(s,"Too few observed training targets")
    def test_all_validation_labels_missing(self):
        s=self.series.copy();s.iloc[800:1040]=np.nan
        self.check(s,"Too few observed validation targets")
    def test_too_few_calibration_labels(self):
        s=self.series.copy();s.iloc[1040:1151]=np.nan
        self.check(s,"Too few observed calibration targets")
    def test_all_holdout_labels_missing(self):
        s=self.series.copy();s.iloc[1200:]=np.nan
        self.check(s,"Too few observed holdout targets")
    def test_negative_or_infinite_rejected(self):
        for v in [-5,float("inf"),float("-inf")]:
            s=self.series.copy();s.iloc[-1]=v
            self.check(s,"finite and nonnegative or NaN")
    def test_off_hour(self):
        s=self.series.copy();s.index=s.index+pd.Timedelta(minutes=30)
        self.check(s,"aligned to the hour")
    def test_bad_index(self):
        self.check(self.series.iloc[::-1],"unique chronological timestamps")
        self.check(pd.concat([self.series,self.series.iloc[-1:]]),"unique chronological timestamps")
        self.check(pd.Series([],dtype=float),"nonempty hourly")

if __name__=="__main__":unittest.main()
