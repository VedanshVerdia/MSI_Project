import pandas as pd
import numpy as np
from .models import predict


def predictions(df, parameters):
    out = df.copy()
    for model, z in parameters.items():
        p, t = predict(df, model, z)
        out[model+"_W"] = p
        out[model+"_res_W"] = df.Pm-p
        if t is not None:
            out[model+"_C"] = t
    return out


def evaluate(df, parameters):
    if df.empty:
        raise ValueError("No matching observations.")
    rows = []
    for model in parameters:
        r = df[model+"_res_W"].values
        total = np.sum((df.Pm-df.Pm.mean())**2)
        t = model+"_C"
        rows.append(dict(model=model, n=len(r), rmse_W=np.sqrt(np.mean(r**2)),
                         mae_W=np.mean(abs(r)), bias_W=np.mean(r),
                         R2=1-r@r/total if total else np.nan,
                         thermal_rmse_C=np.sqrt(((df.Tbom-df[t])**2).mean()) if t in df else np.nan))
    return pd.DataFrame(rows).set_index("model")


def grouped_scores(df, parameters, column):
    parts = {str(group): evaluate(d, parameters) for group, d in df.groupby(column, observed=True)}
    return pd.concat(parts, names=[column, "model"])
