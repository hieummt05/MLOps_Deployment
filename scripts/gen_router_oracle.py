#!/usr/bin/env python3
"""Generate oracle labels for the difficulty router (Pha 2).

For each labelled comment, run all 5 serving tiers and assign the oracle label =
the CHEAPEST tier whose prediction matches the ground-truth sentiment. If no tier
is correct, fall back to the strongest tier (vip). The resulting (text, oracle_tier)
pairs are the training set for the learned router (Sentiment_Router_Model).

Run INSIDE the cluster (e.g. a backend pod) so the in-cluster tier service DNS
resolves. Tunables via env:
  ORACLE_INPUT   input csv with columns text,sentiment   (default /tmp/oracle_input.csv)
  ORACLE_OUTPUT  output csv path                          (default /tmp/router_oracle.csv)
  ORACLE_N       max samples (balanced per class)         (default 2400)
  ORACLE_WORKERS concurrent workers                       (default 4)
"""
import csv, os, sys, time, random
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

INPUT = os.getenv("ORACLE_INPUT", "/tmp/oracle_input.csv")
OUTPUT = os.getenv("ORACLE_OUTPUT", "/tmp/router_oracle.csv")
N = int(os.getenv("ORACLE_N", "2400"))
WORKERS = int(os.getenv("ORACLE_WORKERS", "4"))


def load_balanced(path, n):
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
        random.shuffle(pool)  # random subset of the (ordered) 150k pool for diversity
        out += [(t, lab) for t in pool[:per]]
    random.shuffle(out)
    return out


def predict(tier, text):
    try:
        r = requests.post(f"{TIER_URLS[tier]}/predict",
                          params={"review": text, "project_id": "default"}, timeout=30).json()
        return r.get("sentiment", "neutral")
    except Exception:
        return None


def oracle_for(item):
    text, true = item
    preds = {t: predict(t, text) for t in LADDER}
    for t in LADDER:
        if preds[t] == true:
            return text, t
    return text, "vip"  # no tier correct -> hardest


def main():
    data = load_balanced(INPUT, N)
    print(f"[oracle] {len(data)} samples, {WORKERS} workers", flush=True)
    rows, t0, done = [], time.time(), 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for text, tier in ex.map(oracle_for, data):
            rows.append((text, tier))
            done += 1
            if done % 100 == 0:
                print(f"[oracle] {done}/{len(data)}  ({time.time()-t0:.0f}s)", flush=True)
    dist = defaultdict(int)
    for _, t in rows:
        dist[t] += 1
    with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "oracle_tier"])
        w.writerows(rows)
    print(f"[oracle] DONE {len(rows)} -> {OUTPUT}", flush=True)
    print("[oracle] tier distribution:", dict(dist), flush=True)


if __name__ == "__main__":
    main()
