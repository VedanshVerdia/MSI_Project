import unittest
import numpy as np
import pandas as pd
from src.models import faiman, electrical, lagged, predict
from src.estimation import fit, covariance, linear
from src.preprocessing import load, laboratory, audit
from src.diagnostics import paired_days, correlations
from src.validation import predictions, evaluate
from src.synthetic import experiment


class ModelTests(unittest.TestCase):
    def test_synthetic(self):
        for sd in (0., 1.5):
            truth, params, info = experiment(sd)
            np.testing.assert_allclose(params["Joint"], truth, rtol=.025 if sd else 1e-8)
            np.testing.assert_allclose(params["M3"], truth, rtol=.025 if sd else 1e-8)
            self.assertAlmostEqual(info["M2"]["sigma"], sd, delta=.05)

    def test_rank_and_dof(self):
        with self.assertRaises(ValueError):
            covariance(np.ones(2), np.eye(2))
        with self.assertRaises(ValueError):
            linear(np.ones(8)*800, np.ones(8)*30, np.ones(8)*200)

    def test_laboratory(self):
        z, matrix = laboratory()
        self.assertAlmostEqual(z[1], -.00405)
        self.assertAlmostEqual(electrical(1000, 25, *z[:2]), matrix.iloc[1,2])
        self.assertAlmostEqual(electrical(0, 35, *z[:2]), 0.)
        self.assertLess(faiman(900, 20, 3, *z[2:]), faiman(900, 20, 0, *z[2:]))

    def test_gap_resets(self):
        dates = pd.to_datetime(["2019-01-01 09:00","2019-01-01 09:05","2019-01-01 09:15"])
        g = np.array([300.,500.,800.])
        pred = lagged(dates,g,np.ones(3)*20,np.zeros(3),25,6,10000)
        self.assertAlmostEqual(pred[-1],52.)
        self.assertTrue(32 < pred[1] < 36)

    def test_split_overlap(self):
        with self.assertRaises(ValueError):
            load(validation=["2018-07"])


class FieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = load()
        cls.tr = cls.df.query('status=="valid" and split=="training"')
        cls.va = cls.df.query('status=="valid" and split=="validation"')
        cls.params, cls.info = fit(cls.tr, laboratory()[0])
        cls.output = predictions(cls.va, cls.params)

    def test_counts(self):
        self.assertEqual(len(self.df), 36449)
        self.assertEqual(audit(self.df).valid.sum(), 28534)
        self.assertEqual((len(self.tr), len(self.va)), (9019,8391))
        self.assertTrue(self.tr.index.intersection(self.va.index).empty)

    def test_measured_temperature_not_used_at_inference(self):
        a = predictions(self.va.assign(Tbom=-1000.), self.params)
        for key in ["M1_W","M3_W","Joint_W","M3b_W"]:
            np.testing.assert_allclose(a[key], self.output[key])
        self.assertFalse(np.allclose(a.M2_W, self.output.M2_W))

    def test_weather_only(self):
        weather = self.va[["Gpoa", "AIR_TEMP", "WIND_SPEED"]]
        for key in ["M3", "Joint", "IEC", "M3b"]:
            power, temperature = predict(weather, key, self.params[key])
            np.testing.assert_allclose(power, self.output[key+"_W"])
            np.testing.assert_allclose(temperature, self.output[key+"_C"])

    def test_validation(self):
        s = evaluate(self.output, self.params)
        np.testing.assert_allclose(s.rmse_W, [19.36725,18.20620,17.66884,17.64252,17.713,18.0401],atol=.0001)
        self.assertLess(s.loc["M3b","thermal_rmse_C"],s.loc["M3","thermal_rmse_C"])
        self.assertGreater(s.loc["M3b","rmse_W"],s.loc["M3","rmse_W"])
        np.testing.assert_allclose(self.params["Joint"],self.info["Joint"]["alternative_start_fit"],rtol=1e-4)

    def test_gap_aware_correlations(self):
        c, _ = correlations(self.output,self.output.M3_res_W)
        self.assertEqual(c.pairs.iloc[0],8165)
        self.assertAlmostEqual(c.acf.iloc[0],.016297,places=5)

    def test_bootstrap(self):
        b = paired_days(self.output)
        self.assertEqual(b["days"],87)
        self.assertLess(b["low_W"],b["difference_W"])
        self.assertLess(b["difference_W"],b["high_W"])
