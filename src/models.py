"""All module powers are maximum DC power in W. Temperatures are in °C."""
import numpy as np
from .config import DT


def signals(df):
    return [df[col].to_numpy(float) for col in ("Gpoa", "Tbom", "AIR_TEMP", "WIND_SPEED", "Pm")]


def electrical(g, t, p_ref, delta):
    return p_ref * (g / 1000.0) * (1.0 + delta * (t - 25.0))


def faiman(g, air, wind, u0, u1):
    return air + g / (u0 + u1 * wind)


def lagged(index, g, air, wind, u0, u1, capacity):
    """Solve C*dT/dt = G - (U0+U1*w)(T-air) with interval-mean forcing.

    Break at any gap and initialize at steady state. No measured Tbom is
    needed at prediction time, including on the first reading of each day.
    """
    starts = np.diff(index.to_numpy()) != np.timedelta64(DT, "s")
    def midpoint(x):
        return (x[:-1] + x[1:]) / 2
    k = u0 + u1 * midpoint(wind)
    equilibrium = midpoint(air) + midpoint(g) / k
    decay = np.exp(-DT * k / capacity)
    temp = faiman(g, air, wind, u0, u1)
    for i, gap in enumerate(starts):
        if not gap:
            temp[i+1] = equilibrium[i] + (temp[i] - equilibrium[i]) * decay[i]
    return temp


def predict(data, name, z):
    g = data["Gpoa"].to_numpy(float)
    if name == "M1":
        return z[0] * g / 1000, None
    if name == "M2":
        return electrical(g, data["Tbom"].to_numpy(float), *z), None
    if name not in ("M3", "M3b", "Joint", "IEC"):
        raise ValueError(f"Unknown model {name}")
    air, w = data["AIR_TEMP"].to_numpy(float), data["WIND_SPEED"].to_numpy(float)
    if name == "M3b":
        temp = lagged(data.index, g, air, w, *z[2:])
    else:
        temp = faiman(g, air, w, *z[2:])
    return electrical(g, temp, *z[:2]), temp
