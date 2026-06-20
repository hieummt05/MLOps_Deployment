#!/usr/bin/env python3
"""Calibrate the Auto-Apply cascade escalation threshold tau on labeled data (Plan A).

WHY
  The cascade keeps a tier's answer when its confidence (max predict_proba) >= tau,
  otherwise it escalates to the next, costlier tier (see backend/app.py
  auto_route_predict / AUTO_CONF_THRESHOLD). The current defaults (basic/standard
  0.75, pro/premium 0.80) were chosen by intuition and are not defensible in the
  paper. Following the validation-tuned thresholding of FrugalGPT (Chen et al.,
  2023) and selective-prediction practice, we MEASURE, per tier, accuracy as a
  function of confidence on a labeled set, then pick tau as the smallest threshold
  whose *accepted* predictions (conf >= tau) reach a target accuracy. This turns
  tau into a measured operating point instead of a guess.

WHAT IT PRODUCES (in CALIB_OUT_DIR)
  calibration_raw.csv     tier, confidence, correct  (one row per tier-call)
  calibration_curve.csv   tier, conf_bin_lo, n, accuracy  (reliability curve)
  calibration_tau.csv     scope, tau, coverage, acc_accept, acc_reject  (grid sweep)
  calibration_reliability.png  (only if matplotlib is importable; optional)

HOW TO RUN  (inside the cluster, like gen_router_oracle.py, so tier DNS resolves)
  kubectl -n mlops-sentiment cp scripts/calibrate_cascade_threshold.py <backend-pod>:/tmp/
  kubectl -n mlops-sentiment cp dataset_final/sentiment_dataset_150k.csv <backend-pod>:/tmp/calib_input.csv
  kubectl -n mlops-sentiment exec <backend-pod> -- sh -c \
    'CALIB_INPUT=/tmp/calib_input.csv CALIB_OUT_DIR=/tmp/calib CALIB_N=2400 CALIB_WORKERS=6 \
       python /tmp/calibrate_cascade_threshold.py'

Tunables (env):
  CALIB_INPUT    labeled csv with columns text,sentiment   (default /tmp/calib_input.csv)
  CALIB_OUT_DIR  output dir for csv/plot                    (default /tmp/calib)
  CALIB_N        total balanced samples (over 3 classes)    (default 2400)
  CALIB_WORKERS  concurrent workers                          (default 6)
  CALIB_TARGET   target accept-accuracy for tau*            (default 0.90)
"""
import csv, os, time, random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import requests

random.seed(42)
csv.field_size_limit(10_000_000)

TIER_URLS = {
    "basic": "http://model-service:8000",
    "standard": "http://model-standard-service:8000",
    "pro": "http://model-pro-service:8000",
    "premium": "http://model-premium-service:8000",
    "vip": "http://model-vip-service:8000",
}
LADDER = ["basic", "standard", "pro", "premium", "vip"]
# Tiers that can escalate (vip is the top of the ladder -> never escalates), so a
# unified tau only needs to make sense across these four.
ESCALATING = ["basic", "standard", "pro", "premium"]

INPUT = os.getenv("CALIB_INPUT", "/tmp/calib_input.csv")
OUT_DIR = os.getenv("CALIB_OUT_DIR", "/tmp/calib")
N = int(os.getenv("CALIB_N", "2400"))
WORKERS = int(os.getenv("CALIB_WORKERS", "6"))
TARGET = float(os.getenv("CALIB_TARGET", "0.90"))


def load_balanced(path, n):
    """Same balanced random subset as gen_router_oracle.py for a representative
    pos/neg/neu mix from the (ordered) 150k pool."""
    by_class = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            txt = (row.get("text") or "").strip()
            lab = (row.get("sentiment") or "").strip().lower()
            if txt and lab in ("positive", "negative", "neutral"):
                by_class[lab].append(txt)
    per = max(1, n // 3)
    out = []
    for lab in ("positive", "negative", "neutral"):
        pool = by_class[lab]
        random.shuffle(pool)
        out += [(t, lab) for t in pool[:per]]
    random.shuffle(out)
    return out


def predict(tier, text):
    """Return (sentiment, confidence) from a tier service, or (None, 0.0)."""
    try:
        r = requests.post(f"{TIER_URLS[tier]}/predict",
                          params={"review": text, "project_id": "default"},
                          timeout=30).json()
        return r.get("sentiment", "neutral"), float(r.get("confidence", 0.0) or 0.0)
    except Exception:
        return None, 0.0


def eval_one(task):
    tier, text, true = task
    sent, conf = predict(tier, text)
    correct = 1 if sent == true else 0
    return tier, conf, correct, (sent is not None)


def sweep(pairs, target):
    """pairs = list of (confidence, correct). Sweep tau on a fine grid and return
    rows (tau, coverage, acc_accept, acc_reject) plus the recommended tau* = the
    smallest tau whose accepted set reaches `target` accuracy."""
    rows, tau_star, n = [], None, len(pairs)
    if n == 0:
        return rows, None
    grid = [round(0.50 + 0.01 * i, 2) for i in range(0, 46)]  # 0.50 .. 0.95
    for tau in grid:
        acc = [c for (cf, c) in pairs if cf >= tau]
        rej = [c for (cf, c) in pairs if cf < tau]
        cov = len(acc) / n
        acc_accept = (sum(acc) / len(acc)) if acc else None
        acc_reject = (sum(rej) / len(rej)) if rej else None
        rows.append((tau, round(cov, 4),
                     round(acc_accept, 4) if acc_accept is not None else None,
                     round(acc_reject, 4) if acc_reject is not None else None))
        if tau_star is None and acc_accept is not None and acc_accept >= target and len(acc) >= 20:
            tau_star = tau
    return rows, tau_star


def reliability(pairs):
    """Binned accuracy vs confidence (bin width 0.05)."""
    bins = defaultdict(lambda: [0, 0])  # lo -> [correct, total]
    for cf, c in pairs:
        lo = min(0.95, round((cf // 0.05) * 0.05, 2))
        bins[lo][0] += c
        bins[lo][1] += 1
    out = []
    for lo in sorted(bins):
        cor, tot = bins[lo]
        out.append((lo, tot, round(cor / tot, 4) if tot else None))
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    data = load_balanced(INPUT, N)
    tasks = [(tier, text, true) for (text, true) in data for tier in LADDER]
    print(f"[calib] {len(data)} comments x {len(LADDER)} tiers = {len(tasks)} calls, "
          f"{WORKERS} workers, target_acc={TARGET}", flush=True)

    by_tier = defaultdict(list)   # tier -> [(conf, correct)]
    t0, done, errors = time.time(), 0, 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for tier, conf, correct, ok in ex.map(eval_one, tasks):
            if ok:
                by_tier[tier].append((conf, correct))
            else:
                errors += 1
            done += 1
            if done % 1000 == 0:
                print(f"[calib] {done}/{len(tasks)}  ({time.time()-t0:.0f}s)", flush=True)
    print(f"[calib] collected, errors={errors}", flush=True)

    # raw
    with open(os.path.join(OUT_DIR, "calibration_raw.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tier", "confidence", "correct"])
        for tier in LADDER:
            for cf, c in by_tier[tier]:
                w.writerow([tier, round(cf, 6), c])

    # reliability curve
    with open(os.path.join(OUT_DIR, "calibration_curve.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tier", "conf_bin_lo", "n", "accuracy"])
        for tier in LADDER:
            for lo, ntot, acc in reliability(by_tier[tier]):
                w.writerow([tier, lo, ntot, acc])

    # tau sweep: per escalating tier + a unified pool over all escalating tiers
    pooled = [p for tier in ESCALATING for p in by_tier[tier]]
    scopes = [(t, by_tier[t]) for t in ESCALATING] + [("UNIFIED_escalating", pooled)]
    tau_recos = {}
    with open(os.path.join(OUT_DIR, "calibration_tau.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["scope", "tau", "coverage", "acc_accept", "acc_reject"])
        for scope, pairs in scopes:
            rows, tau_star = sweep(pairs, TARGET)
            tau_recos[scope] = tau_star
            for tau, cov, aa, ar in rows:
                w.writerow([scope, tau, cov, aa, ar])

    # human-readable summary
    print("\n==================== CALIBRATION SUMMARY ====================", flush=True)
    print(f"{'tier':<20}{'n':>7}{'overall_acc':>13}{'tau* (acc>='+str(TARGET)+')':>22}", flush=True)
    for tier in LADDER:
        pairs = by_tier[tier]
        n = len(pairs)
        oacc = round(sum(c for _, c in pairs) / n, 4) if n else None
        _, ts = sweep(pairs, TARGET) if tier in ESCALATING else ([], "n/a (top tier)")
        print(f"{tier:<20}{n:>7}{str(oacc):>13}{str(ts):>22}", flush=True)
    print("-" * 60, flush=True)
    print(f"UNIFIED tau* over {ESCALATING} = {tau_recos.get('UNIFIED_escalating')}", flush=True)
    print("Current code defaults: basic/standard=0.75, pro/premium=0.80", flush=True)
    print(f"Outputs in {OUT_DIR}/: calibration_raw.csv, calibration_curve.csv, calibration_tau.csv", flush=True)

    # optional plot (skipped silently if matplotlib unavailable, e.g. in pod)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(7, 5))
        for tier in LADDER:
            curve = reliability(by_tier[tier])
            xs = [lo + 0.025 for lo, ntot, acc in curve if acc is not None]
            ys = [acc for lo, ntot, acc in curve if acc is not None]
            if xs:
                plt.plot(xs, ys, marker="o", label=f"{tier} (n={len(by_tier[tier])})")
        ut = tau_recos.get("UNIFIED_escalating")
        if ut:
            plt.axvline(ut, ls="--", color="k", alpha=0.6, label=f"unified tau*={ut}")
        plt.axhline(TARGET, ls=":", color="r", alpha=0.6, label=f"target acc={TARGET}")
        plt.xlabel("confidence (max predict_proba)"); plt.ylabel("accuracy")
        plt.title("Cascade calibration: confidence vs accuracy per tier")
        plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
        out = os.path.join(OUT_DIR, "calibration_reliability.png")
        plt.savefig(out, dpi=130)
        print(f"[calib] plot -> {out}", flush=True)
    except Exception as e:
        print(f"[calib] plot skipped ({e}); run analysis on host venv with matplotlib", flush=True)


if __name__ == "__main__":
    main()
