"""Keep source time, never impute weather, and assign one reason per excluded row."""
import numpy as np
import pandas as pd
import openpyxl
from .config import RAW, TRAIN, VALIDATE, LIMIT

COLUMNS = ["Pm", "Tbom", "Gpoa", "AIR_TEMP", "WIND_SPEED"]


def laboratory():
    workbook = openpyxl.load_workbook(RAW / "IEC61853_1-2.xlsx", data_only=True)
    sheet = workbook["61853-1 & 2"]
    if (sheet["A10"].value, sheet["C8"].value) != (1000, 25):
        raise ValueError("Check IEC reference grid coordinates.")
    values = np.array([sheet[cell].value for cell in ("C10", "K9", "U9", "V9")], float)
    values[1] /= 100  # percent per degree to fractional change per degree
    matrix = pd.DataFrame([[cell.value for cell in row] for row in sheet["A9:E15"]],
                          columns=["G_W_m2", "15_C_W", "25_C_W", "50_C_W", "75_C_W"])
    workbook.close()
    return values, matrix


def daylight(df, threshold=LIMIT):
    missing = ~np.isfinite(df[COLUMNS]).all(axis=1)
    outside = (df.Gpoa <= threshold) | (df.Pm <= 0) | (df.WIND_SPEED < 0)
    conflict = df.Pm > df.Voc * df.Isc
    return np.select([missing, outside, conflict], ["missing", "daylight", "electrical"], "valid")


def load(threshold=LIMIT, validation=VALIDATE):
    if set(TRAIN).intersection(validation):
        raise ValueError("A training month cannot be a validation month.")
    frames = []
    for path in sorted(RAW.glob("*.csv")):
        df = pd.read_csv(path, sep=";", skipinitialspace=True)
        df.index = pd.to_datetime(df.Date + " " + df.Time, format="%d.%m.%Y %H:%M:%S")
        if not (df.index.strftime("%Y_%m") == path.stem).all():
            raise ValueError(f"Month mismatch in {path.name}")
        frames.append(df.drop(columns=["Date", "Time"]))
    data = pd.concat(frames)
    data.index.name = "source_time"
    t = data.index
    if not (t.is_unique and t.is_monotonic_increasing and (t == t.floor("5min")).all()):
        raise ValueError("Unexpected time order, duplicate or off-grid timestamp.")
    data["month"] = t.strftime("%Y-%m")
    expected = list(pd.period_range("2018-07", "2019-06", freq="M").astype(str))
    if list(data.month.unique()) != expected:
        raise ValueError("Expected the complete July 2018 to June 2019 series.")
    data["status"] = daylight(data, threshold)
    data["split"] = np.select([data.month.isin(TRAIN), data.month.isin(validation)],
                              ["training", "validation"], "exploration")
    return data


def audit(data):
    out = pd.crosstab(data.month, data.status).reindex(
        columns=["valid", "missing", "daylight", "electrical"], fill_value=0)
    out["total"] = out.sum(axis=1)
    ok = data[data.status == "valid"]
    out["valid_days"] = ok.groupby("month").apply(
        lambda group: group.index.normalize().nunique(), include_groups=False)
    out["split"] = data.groupby("month").split.first()
    return out
