"""Replay the frozen validation grid; no test set is loaded."""
from pathlib import Path
import hashlib, json

def select(grid):
    rows={round(row["threshold"]*100):row for row in grid
          if 0<=row["threshold"]<=1 and abs(round(row["threshold"]*100)-row["threshold"]*100)<1e-8}
    if set(rows)!=set(range(101)):
        raise ValueError("Incomplete threshold grid")
    baseline=rows[95]
    allowed=[r for r in rows.values() if r["vip_rate"]<baseline["vip_rate"] and
        all(0<=r[k]<=1 and r[k]>=baseline[k]-0.01 for k in ("accuracy","macro_f1_8"))]
    return min(allowed,key=lambda r:(r["vip_rate"],-r["macro_f1_8"]),default=baseline)

if __name__=="__main__":
    data=Path("data/process/models/emotion_single_50k_v1_refit/policy.json").read_bytes()
    if hashlib.sha256(data).hexdigest()!="d327dbc53249d3b6d83a3b7012b480f7cd0210e17152704200dad2e1b7cd9f18":
        raise ValueError("Unknown validation grid")
    print("single-50k-v1:single-50k-v1",select(json.loads(data)["grid"]))
