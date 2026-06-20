#!/usr/bin/env python3
"""Host-side analysis of cascade calibration (Plan A), step 2.

Reads calib_results/calibration_raw.csv (tier, confidence, correct) produced in
the cluster by calibrate_cascade_threshold.py and turns it into the evidence for
choosing the escalation threshold tau:
  - per-tier reliability curve over the full confidence range (3-class proba in
    [0.33, 1.0]), so we can see the overconfident region;
  - a tau sweep with coverage / accept-accuracy / reject-accuracy;
  - for each escalating tier, the tau at which the rejected set is actually worse
    than the NEXT tier overall (i.e. escalation is justified), with its
    escalation rate -- this is the cost<->accuracy operating point;
  - plots saved to calib_results/.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "calib_results")
LADDER = ["basic", "standard", "pro", "premium", "vip"]
ESCALATING = ["basic", "standard", "pro", "premium"]

df = pd.read_csv(os.path.join(RES, "calibration_raw.csv"))
overall = df.groupby("tier")["correct"].mean().to_dict()
nextacc = {ESCALATING[i]: overall[LADDER[LADDER.index(ESCALATING[i]) + 1]] for i in range(len(ESCALATING))}

print("=== per-tier overall accuracy (fresh 2400 sample) ===")
for t in LADDER:
    print(f"  {t:<9} n={int((df.tier==t).sum()):<5} acc={overall[t]:.4f}")

# ---- reliability curve (bin width 0.05) ----
def curve(sub):
    bins = np.arange(0.30, 1.0001, 0.05)
    sub = sub.copy()
    sub["bin"] = pd.cut(sub["confidence"], bins, include_lowest=True)
    g = sub.groupby("bin", observed=True)["correct"].agg(["mean", "count"])
    return g

# ---- tau sweep on the FULL range, per escalating tier + pooled ----
GRID = np.round(np.arange(0.34, 0.951, 0.01), 2)

def sweep(sub):
    n = len(sub)
    rows = []
    for tau in GRID:
        acc = sub[sub.confidence >= tau]["correct"]
        rej = sub[sub.confidence < tau]["correct"]
        rows.append({
            "tau": tau,
            "coverage": len(acc) / n,
            "escalation_rate": len(rej) / n,
            "acc_accept": acc.mean() if len(acc) else np.nan,
            "acc_reject": rej.mean() if len(rej) else np.nan,
            "n_reject": len(rej),
        })
    return pd.DataFrame(rows)

print("\n=== per escalating tier: tau where escalation is JUSTIFIED ===")
print("(rejected-set accuracy < next tier's overall accuracy => sending them up helps)")
reco = {}
for t in ESCALATING:
    sw = sweep(df[df.tier == t])
    nx = nextacc[t]
    # smallest tau where rejected set is meaningfully worse than next tier and
    # the rejected set is non-trivial (>=2% of traffic)
    cand = sw[(sw.acc_reject < nx) & (sw.escalation_rate >= 0.02)]
    tau_j = float(cand.tau.iloc[0]) if len(cand) else np.nan
    reco[t] = tau_j
    at = sw[sw.tau == round(tau_j, 2)] if not np.isnan(tau_j) else None
    if at is not None and len(at):
        r = at.iloc[0]
        print(f"  {t:<9} next={nx:.3f}  tau_justified={tau_j:.2f}  "
              f"escalate={r.escalation_rate*100:4.1f}%  acc_reject={r.acc_reject:.3f}  acc_accept={r.acc_accept:.3f}")
    else:
        print(f"  {t:<9} next={nx:.3f}  no tau in grid makes escalation worthwhile "
              f"(confidence does not separate errors well on this easy data)")

# ---- unified tau: pooled over escalating tiers, several operating points ----
pooled = df[df.tier.isin(ESCALATING)]
swp = sweep(pooled)
print("\n=== unified (pooled escalating) operating points ===")
for tau in [0.50, 0.60, 0.70, 0.75, 0.80]:
    r = swp.iloc[(swp.tau - tau).abs().argmin()]
    print(f"  tau={r.tau:.2f}  escalate={r.escalation_rate*100:5.1f}%  "
          f"acc_accept={r.acc_accept:.4f}  acc_reject={r.acc_reject:.4f}")

# save sweeps
swp.to_csv(os.path.join(RES, "unified_sweep.csv"), index=False)

# ---- plots ----
# (1) reliability per tier
plt.figure(figsize=(7.2, 5))
for t in LADDER:
    g = curve(df[df.tier == t])
    xs = [iv.mid for iv in g.index]
    plt.plot(xs, g["mean"], marker="o", label=f"{t} (acc={overall[t]:.3f})")
plt.axhline(0.90, ls=":", color="r", alpha=0.6, label="acc=0.90")
plt.xlabel("confidence (max predict_proba)"); plt.ylabel("accuracy in bin")
plt.title("Reliability: confidence vs accuracy per tier")
plt.legend(fontsize=8); plt.grid(alpha=0.3); plt.tight_layout()
plt.savefig(os.path.join(RES, "reliability_per_tier.png"), dpi=140)

# (2) unified cost<->accuracy tradeoff
fig, ax1 = plt.subplots(figsize=(7.2, 5))
ax1.plot(swp.tau, swp.escalation_rate * 100, color="tab:orange", label="escalation rate %")
ax1.set_xlabel("threshold tau"); ax1.set_ylabel("escalation rate (%)", color="tab:orange")
ax2 = ax1.twinx()
ax2.plot(swp.tau, swp.acc_accept, color="tab:blue", label="accuracy of KEPT answers")
ax2.set_ylabel("accuracy of kept (conf>=tau)", color="tab:blue")
plt.title("Unified threshold: cost (escalation) vs accuracy of kept answers")
fig.tight_layout()
plt.savefig(os.path.join(RES, "unified_tradeoff.png"), dpi=140)

print("\nplots -> calib_results/reliability_per_tier.png, unified_tradeoff.png")
print("sweep -> calib_results/unified_sweep.csv")
