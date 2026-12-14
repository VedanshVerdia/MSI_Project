"""Estimate maximum DC power from weather alone using the fitted two-stage M3."""
import argparse
import json
import math
from src.config import ROOT
from src.models import faiman, electrical


def forecast(g, air, wind):
    path = ROOT / "results" / "tables" / "fit.json"
    if not path.exists():
        raise ValueError("Run python main.py --mode real first.")
    fit = json.loads(path.read_text(encoding="utf-8"))
    limit = fit["options"]["threshold"]
    if not all(map(math.isfinite, (g, air, wind))) or g <= limit or wind < 0:
        raise ValueError(f"Use finite inputs, irradiance above {limit:g} W/m² and nonnegative wind.")
    p_ref, delta, u0, u1 = fit["parameters"]["M3"]
    temp = faiman(g, air, wind, u0, u1)
    return temp, electrical(g, temp, p_ref, delta)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--irradiance", type=float, required=True, help="Plane-of-array W/m²")
    cli.add_argument("--air", type=float, required=True, help="Ambient °C")
    cli.add_argument("--wind", type=float, required=True, help="Wind speed in m/s")
    args = cli.parse_args()
    try:
        t, power = forecast(args.irradiance, args.air, args.wind)
    except ValueError as exc:
        cli.error(str(exc))
    print("Two-stage M3 | steady-state estimate for this module")
    print(f"Module temperature {t:.1f} °C | Maximum DC power {power:.1f} W")
    bounds = json.loads((ROOT / "results" / "tables" / "fit.json").read_text(encoding="utf-8"))["training_ranges"]
    for signal, value in zip(("Gpoa", "AIR_TEMP", "WIND_SPEED"), (args.irradiance, args.air, args.wind)):
        low, high = bounds[signal]
        if not low <= value <= high:
            print(f"Extrapolation for {signal}. Observed training range {low:.4g} to {high:.4g}.")
