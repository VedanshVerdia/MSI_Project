"""Reproduce the private MSI project from the supplied Task 13 measurements."""
import os
for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(variable, "1")
import argparse
import json
import pandas as pd
import numpy as np
from src.config import ROOT, TRAIN, VALIDATE, LEVEL, LIMIT
from src.preprocessing import load, audit, laboratory
from src.estimation import fit, linear
from src.models import signals
from src.diagnostics import correlations, paired_days, parameter_table
from src.validation import predictions, evaluate, grouped_scores
from src.synthetic import verify


def run(args):
    chosen = (args.validation_month,) if args.validation_month else VALIDATE
    source = load(args.threshold, chosen)
    lab, matrix = laboratory()
    good = source[source.status == "valid"]
    training = good[good.split == "training"]
    parameters, info = fit(training, lab, args.wls, args.no_wind)
    pred = predictions(good, parameters)
    valid = pred[pred.split == "validation"].copy()
    if not len(valid):
        raise ValueError("The chosen settings leave no validation rows.")
    scores = evaluate(valid, parameters)
    print("Training:", len(training), "Validation:", len(valid))
    print(scores.round(5).to_string())
    gap = paired_days(valid, args.confidence)
    print("Paired M3 minus M2 RMSE by day", gap)
    default = (args.threshold == LIMIT and not args.wls and not args.no_wind
               and args.confidence == LEVEL and chosen == VALIDATE)
    run_name = f"g{args.threshold:g}_wls{int(args.wls)}_calm{int(args.no_wind)}_ci{args.confidence:g}_{args.validation_month or 'all'}"
    out = ROOT/"results" if default else ROOT/"experiments"/run_name
    tables, figures = out/"tables", out/"figures"
    processed = ROOT/"data"/"processed" if default else out/"processed"
    for folder in (tables, figures, processed):
        folder.mkdir(parents=True, exist_ok=True)
    source[source.status != "valid"].to_csv(processed/"excluded.csv")
    for group, df in pred.groupby("split"):
        df.to_csv(processed/(group+".csv"))
    matrix.to_csv(tables/"IEC_power_grid.csv", index=False)
    audit(source).to_csv(tables/"audit.csv")
    scores.to_csv(tables/"validation.csv")
    grouped_scores(pred, parameters, "month").to_csv(tables/"monthly.csv")
    valid["band_W_m2"] = pd.cut(valid.Gpoa, [0, 400, 800, float("inf")])
    grouped_scores(valid, parameters, "band_W_m2").to_csv(tables/"by_irradiance.csv")
    param_table = parameter_table(parameters, info, args.confidence)
    param_table.to_csv(tables/"parameters.csv", index=False)
    g, t, _, _, y = signals(training)
    weights = {}
    for weighted in [False, True]:
        m, s = linear(g, t, y, weighted)
        weights["WLS" if weighted else "OLS"] = dict(estimate=m, se=s["se"], covariance=s["cov"])
    q_stats = {}
    for name in parameters:
        c, q_stats[name] = correlations(valid, valid[name+"_res_W"])
        c.to_csv(tables/(name+"_correlations.csv"), index=False)
    tr_pred = pred[pred.split == "training"]
    thermal_r = tr_pred.Tbom - tr_pred.M3_C
    c, _ = correlations(tr_pred, thermal_r)
    c.to_csv(tables/"thermal_training.csv", index=False)
    rapid = (tr_pred.Gpoa.diff().abs() >= 200) & (tr_pred.index.to_series().diff().dt.total_seconds() == 300)
    # Compare consecutive thermal errors on intervals with large irradiance changes.
    rapid_corr = thermal_r[rapid].corr(thermal_r.shift()[rapid])
    ranges = {col: [float(training[col].min()), float(training[col].max())]
              for col in ("Gpoa", "AIR_TEMP", "WIND_SPEED")}
    run_info = dict(training_ranges=ranges, training=TRAIN, validation=chosen, options=vars(args), fit=info, lab=lab,
                    parameters=parameters, weights=weights, paired_days=gap, ljung_box=q_stats,
                    thermal_lag_1=c.acf.iloc[0], rapid_pairs=int(rapid.sum()), rapid_corr=rapid_corr)
    (tables/"fit.json").write_text(json.dumps(run_info, indent=2, default=lambda v: v.tolist()), encoding="utf-8")
    if not args.tables_only:
        from src.visualization import make_figures
        make_figures(pred, valid, scores, parameters, info, figures, args.confidence)
        if default:
            from src.demo import build
            build(valid, scores, parameters)
    print("Results in", out.relative_to(ROOT))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode", choices=["real", "synthetic"], default="real")
    cli.add_argument("--threshold", type=float, default=LIMIT, help="Require Gpoa strictly above this W/m²")
    cli.add_argument("--wls", action="store_true", help="Weight M2 by 1/G² and reuse in two-stage models")
    cli.add_argument("--no-wind", action="store_true", help="Refit thermal models with U1 fixed at zero")
    cli.add_argument("--confidence", type=float, default=LEVEL)
    cli.add_argument("--validation-month", choices=VALIDATE)
    cli.add_argument("--outliers", type=int, default=0, help="Synthetic verification only")
    cli.add_argument("--tables-only", action="store_true")
    args = cli.parse_args()
    if not 0 < args.confidence < 1 or not 0 <= args.threshold <= 800:
        cli.error("Use a confidence level between 0 and 1 and a cutoff between 0 and 800 W/m².")
    if not 0 <= args.outliers <= 15000 or (args.outliers and args.mode != "synthetic"):
        cli.error("Use --outliers 0..15000 with --mode synthetic.")
    if args.mode == "synthetic":
        verify(args.outliers)
    else:
        run(args)
