# Physics-Informed Identification of Photovoltaic Module Performance under Real Weather Conditions

**Vedansh Verdia and Faisal Ullah Khan**  
Modelling and System Identification · University of Freiburg · Winter 2026/27

Can weather measurements replace a sensor on the back of a photovoltaic module when predicting its maximum DC power?

Two-stage M3 uses the temperature sensor during calibration. It then predicts power from in-plane irradiance, ambient temperature and wind speed alone. Across 8,391 held-out five-minute measurements, it reduced power RMSE from **18.21 W to 17.67 W** compared with using measured panel temperature. This result applies to this module and these daylight conditions.

## Getting started

Download the 13 inputs listed in [the data guide](data/README.md) into `data/raw/`. Run the commands below to generate the plots and offline interactive demo. Open `demo/Solar_Demo.html` in your browser and choose a validation day or vary the wind speed.

## Reproduce the study

Run from the repository root. The reference results were produced with Python 3.12.16 on Linux. Use Python 3.12 with the pinned packages. The first dependency installation normally needs internet access.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify_inputs.py
.\.venv\Scripts\python.exe main.py --mode real
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe main.py --mode synthetic
```

For the shorter commands in the guide, select this virtual environment as the Python interpreter in VS Code or replace `python` with `.\.venv\Scripts\python.exe`.

### Linux or macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python verify_inputs.py
python main.py --mode real
python -m unittest discover -v
python main.py --mode synthetic
```

The single real-data command rebuilds the processed CSVs, scores, uncertainty analysis, figures and offline demo. The downloaded data files stay untouched. To run just the prediction after fitting, use the following command.

```bash
python predict.py --irradiance 900 --air 25 --wind 4
```

Expected result is **45.1 °C and 236.1 W**. This command uses only the saved M3 parameters and three weather inputs. It rejects irradiance at or below 100 W/m², negative wind and nonfinite inputs. It flags values outside each training range. Even within those ranges, some combinations of weather may have little training support.

## Study design

The source contains 36,449 timestamps from July 2018 through June 2019. Filtering leaves 28,534 eligible rows. See [data provenance, units and exclusions](data/README.md).

| Role | Months | Observations |
|---|---|---:|
| Fit coefficients | July and October 2018, January and April 2019 | 9,019 |
| Compare models | August 2018, February and May 2019 | 8,391 |
| Explore other months | September, November and December 2018, March and June 2019 | 11,124 |

The split compares months across seasons within the same year of observations. It uses no random point split. Every fitted coefficient uses training rows only. The report compares models using validation rows. The sensitivity runs revisit the same months and are exploratory. Testing the recommendation on a different year or module would require new observations.

### Equations

Write `x = G / 1000` for irradiance in W/m² divided by 1,000 W/m². Use °C for temperatures, m/s for wind and W for power.

| Model | Calculation and identification |
|---|---|
| M1 | `P = P_ref x`. Fit one effective scale by linear least squares. |
| M2 | `P = P_ref x (1 + δ(T − 25))`. Fit the columns `x` and `x(T − 25)` by least squares. Divide the second coefficient by the first to recover δ. |
| M3 | Estimate `T = A + G/(U₀ + U₁w)` by minimizing temperature residuals in training. Substitute this estimate for T in the fitted M2 equation. |
| Joint | Minimize power residuals over all four coefficients in M3. Compare two starting points. Temperature readings do not enter this objective. |
| IEC | Insert the workbook's four laboratory values in the M3 equations. The full tabulated grid is also exported for inspection. |
| M3b | Refit thermal coefficients and heat capacity against temperature. Solve `C dT/dt = G − (U₀ + U₁w)(T − A)` using the exact exponential step for constant interval-mean forcing. Restart at equilibrium after a gap. Use M2 for power. |

M3b is an exploratory check. Lag-one thermal autocorrelation was 0.524 overall. The correlation across 422 consecutive pairs with an irradiance jump of at least 200 W/m² was −0.022. That subset alone gives little evidence of persistent errors during rapid changes. The lag estimate uses weather from both ends of each completed interval.

### Reference results

| Model | Power RMSE in W | MAE in W | R² | Temperature RMSE in °C |
|---|---:|---:|---:|---:|
| M1 | 19.37 | 11.67 | 0.9339 | — |
| M2 | 18.21 | 8.38 | 0.9416 | — |
| **Two-stage M3** | **17.67** | **8.30** | **0.9450** | **2.68** |
| Joint | 17.64 | 7.88 | 0.9452 | 4.77 |
| IEC | 17.71 | 8.26 | 0.9447 | 3.00 |
| M3b | 18.04 | 8.49 | 0.9427 | 1.86 |

M3 yields a useful balance between temperature and power prediction. Joint fitting minimizes power RMSE here. M3b gives the best temperature RMSE. These comparisons do not establish which sensor or model causes a particular discrepancy.

| Validation month | Samples | M2 RMSE in W | M3 RMSE in W |
|---|---:|---:|---:|
| August 2018 | 3,248 | 17.74 | 17.24 |
| February 2019 | 2,166 | 17.43 | 16.75 |
| May 2019 | 2,977 | 19.23 | 18.75 |

All residual columns use measured minus predicted. Compute RMSE from the squared errors pooled over the underlying observations. MAE averages absolute errors. R² compares squared error with the variance sum around the evaluation sample mean. A blank temperature metric means the model does not predict temperature.

### Uncertainty and diagnostic limits

The fits use linear least squares and bounded nonlinear least squares. The local covariance estimate uses the SVD of the design or Jacobian, with residual variance estimated using N − d degrees of freedom. The transformation from fitted electrical coefficients to δ uses the delta method. The plots show two-parameter chi-square contours. The reported intervals assume locally correct models with independent Gaussian errors of equal variance. Regressor noise, gaps and changing residual variance can invalidate those assumptions. Correlations skip pairs crossing gaps. The Ljung–Box p-values are approximate.

The separate paired bootstrap uses seed 4512 and 10,000 resamples of complete observed days within each validation month. It recomputes both pooled RMSEs on matching samples. The 95% interval for M3 minus M2 is −0.63 to −0.44 W conditional on the fitted models and months. It does not account for refitting or weather dependence across days.

## Live exercises and verification

```bash
python main.py --threshold 250 --tables-only
python main.py --wls --tables-only
python main.py --no-wind --tables-only
python main.py --confidence 0.99 --tables-only
python main.py --validation-month 2019-02 --tables-only
python main.py --mode synthetic --outliers 20
```

Nondefault field runs save to `experiments/`. Remove `--tables-only` to generate their figures. The fixed report text and slide numbers describe the default run. Update them by hand if you change the baseline.

- The Python suite covers 11 Python checks including laboratory coordinates, recovery of known coefficients, disjoint months, weather-only deployment, gap resets and reference scores.
- Synthetic verification shows recovery to relative tolerance 10⁻⁸ without noise and estimated noise SD 1.49 W for a 1.5 W injection. Separate synthetic samples test robustness to outliers. Synthetic values never enter the field tables.
- The first five commands reproduce the sensitivity analysis.
- Demo checks compare all 50,346 embedded power estimates and 522 model-day RMSE values to the Python CSVs. The optional command `node tests/verify_demo.cjs` runs the bundled script in a minimal simulated DOM. Use only a locally generated, trusted demo file for this test.

## Find a result or edit the project

| File or directory | Purpose |
|---|---|
| `src/config.py`, `src/preprocessing.py` | Paths, months, daylight exclusions, source parsing, IEC lookup and audit |
| `src/models.py`, `src/estimation.py` | Physical equations, solver bounds, initial conditions, uncertainty and weights |
| `src/diagnostics.py`, `src/validation.py` | Resampling, confidence limits, residual tests and grouped metrics |
| `src/visualization.py`, `src/demo.py`, `src/demo_template.html` | Regenerate every figure and the standalone demo |
| `results/tables/fit.json` | Coefficients, singular values, covariance matrices, options and bootstrap results |
| `results/tables/validation.csv`, `monthly.csv`, `by_irradiance.csv` | Validation totals, all-month comparison and validation by irradiance |
| `results/figures/` | Vector PDFs and PNG copies of the plots |
| `data/processed/` | Predictions by split, residuals and excluded observations with reasons |

## Presentation

After the real-data run, change to the presentation directory and compile MSI_Solar.tex with pdfLaTeX twice to build the five-slide Beamer presentation.

**AI assistance.** ChatGPT generated the implementation, ran numerical and interaction checks, and prepared the visualizations, report and speaking materials using the supplied project workflow and data. Both presenters should review the derivations, verify the results locally and adapt the spoken wording to their own delivery.
