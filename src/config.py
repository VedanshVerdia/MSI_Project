"""Frozen field experiment. The CLI writes sensitivity runs to separate folders."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TRAIN = ("2018-07", "2018-10", "2019-01", "2019-04")
VALIDATE = ("2018-08", "2019-02", "2019-05")
LIMIT = 100.0  # W/m², strict
LEVEL = 0.95
SEED = 4512
DT = 300  # s
