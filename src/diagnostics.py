"""Descriptive residual checks, gap-aware correlations and conditional paired resampling."""
import numpy as np
import pandas as pd
from scipy.stats import chi2, norm
from .config import SEED, DT


def correlations(df, residual, lags=12):
    """Lag k compares e(t) with each signal at t-k. Skip pairs spanning any gap."""
    x = np.asarray(residual)
    x = x - x.mean()
    tx = np.diff(df.index.to_numpy()) == np.timedelta64(DT, "s")
    segment = np.r_[0, (~tx).cumsum()]
    signals = {"acf": x, **{c: df[c].values for c in ["Gpoa", "Tbom", "AIR_TEMP", "WIND_SPEED"]}}
    series = []
    for k in range(1, lags+1):
        keep = segment[k:] == segment[:-k]
        item = {"lag_min": k * DT / 60, "pairs": int(keep.sum())}
        for name, z in signals.items():
            z = z - z.mean()
            den = np.linalg.norm(x)*np.linalg.norm(z)
            item[name] = x[k:][keep] @ z[:-k][keep] / den if den else np.nan
        series.append(item)
    result = pd.DataFrame(series)
    n = len(df)
    q = n*(n+2)*np.sum(result.acf.to_numpy()**2 / (n - np.arange(1, lags+1)))
    # Gaps make the usual chi-square reference approximate.
    return result, {"Q": q, "lags": lags, "p_approx": chi2.sf(q, lags)}


def parameter_table(params, info, level):
    z = norm.ppf((1+level)/2)
    names = ["P_ref_W", "delta_per_C", "U0_W_m2_K", "U1_W_s_m3_K", "C_J_m2_K"]
    rows = []
    for model, p in params.items():
        for j, value in enumerate(p):
            src, k = model, j
            if model in ("M3", "M3b"):
                src = "M2" if j < 2 else ("Thermal" if model == "M3" else "M3b_thermal")
                k = j if j < 2 else j-2
            se = np.nan
            if src in info:
                s = info[src]["se"]
                if j == 4:
                    se = s[-1]
                elif j == 3 and value == 0:
                    se = np.nan
                else:
                    se = s[k]
            rows.append([model, names[j], value, se, level, value-z*se, value+z*se])
    return pd.DataFrame(rows, columns=["model","parameter","estimate","local_se","level","low","high"])


def paired_days(data, level=.95, repeats=10000):
    """Resample whole dates within each month. Keep both models on exactly the same rows.

    This conditions on the fitted models and the three selected months. It does
    not represent uncertainty from re-training or transfer to new sites.
    """
    day = pd.DataFrame({"n": 1, "m2": data.M2_res_W**2, "m3": data.M3_res_W**2},
                       index=data.index).groupby(data.index.normalize()).sum()
    rng = np.random.default_rng(SEED)
    sample = np.zeros((repeats, 3))
    for _, part in day.groupby(day.index.to_period("M")):
        sel = rng.integers(0, len(part), size=(repeats, len(part)))
        sample += part.values[sel].sum(axis=1)
    delta = np.sqrt(sample[:, 2]/sample[:, 0]) - np.sqrt(sample[:, 1]/sample[:, 0])
    lo, hi = np.quantile(delta, [(1-level)/2, (1+level)/2])
    return dict(days=len(day), repeats=repeats, level=level, low_W=lo, high_W=hi,
                difference_W=np.sqrt(day.m3.sum()/day.n.sum())-np.sqrt(day.m2.sum()/day.n.sum()))
