"""Pack the validation readings and fitted parameters into one offline file."""
import json
from .config import ROOT


def build(valid, scores, params):
    fields = ["Pm", "Gpoa", "Tbom", "AIR_TEMP", "WIND_SPEED", "M1_W", "M2_W", "M3_W", "Joint_W", "IEC_W", "M3b_W"]
    days = {}
    for key, group in valid.groupby(valid.index.strftime("%Y-%m-%d")):
        days[key] = [[ts.hour*60 + ts.minute, *row] for ts, row in zip(group.index, group[fields].round(9).values.tolist())]
    data = {"days": days, "params": {k:v.tolist() for k,v in params.items()},
            "errors": scores.rmse_W.to_dict()}
    template = (ROOT/"src"/"demo_template.html").read_text(encoding="utf-8")
    (ROOT/"demo").mkdir(exist_ok=True)
    (ROOT/"demo"/"Solar_Demo.html").write_text(
        template.replace("__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False)), encoding="utf-8")
