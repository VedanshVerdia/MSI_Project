"""Verification with known truth, independently of the field observations."""
import numpy as np
import pandas as pd
from .config import SEED
from .estimation import fit
from .models import electrical, faiman


def experiment(sd=0., seed=SEED, n=15000, outliers=0):
    rng = np.random.default_rng(seed)
    g, a, w = rng.uniform([110, -5, 0], [1150, 38, 7], (n, 3)).T
    truth = np.array([300., -.004, 25., 6.8])
    t = faiman(g, a, w, *truth[2:])
    y = electrical(g, t, *truth[:2]) + rng.normal(0, sd, n)
    if outliers:
        y[rng.choice(n, outliers, replace=False)] += 100
    df = pd.DataFrame(dict(Gpoa=g, Tbom=t, AIR_TEMP=a, WIND_SPEED=w, Pm=y))
    params, info = fit(df, np.array([286., -.00405, 29.84, 3.44]), dynamic=False)
    return truth, params, info


def verify(outliers=0):
    for sd in (0., 1.5):
        truth, params, info = experiment(sd)
        for key in ["M3", "Joint"]:
            np.testing.assert_allclose(params[key], truth, rtol=.025 if sd else 1e-8)
        if abs(info["M2"]["sigma"]-sd) > .05:
            raise AssertionError("Synthetic noise check failed.")
        print("Noise SD (W)", sd, "Joint fit", params["Joint"], "M2 sigma", info["M2"]["sigma"])
    # Coverage is an ensemble property. Do not select one lucky noisy trial.
    draws = [experiment(1.5, SEED+i, 800) for i in range(100)]
    p = np.array([m["M2"] for _, m, _ in draws])
    s = np.array([z["M2"]["se"] for _, _, z in draws])
    print("M2 mean error over 100 trials", (p-truth[:2]).mean(axis=0))
    print("M2 local 95% coverage", (abs(p-truth[:2]) <= 1.96*s).mean(axis=0))
    if outliers:
        _, p, _ = experiment(1.5, outliers=outliers)
        print("M2 after adding 100 W to", outliers, "samples", p["M2"])
