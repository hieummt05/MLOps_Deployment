"""Cascade tau-sweep + router-oracle build on the frozen calib_2400 set.

Loads all five registered models from MLflow, computes per-tier predicted
labels + max-softmax confidence for every calibration comment, then:
  1) sweeps tau over candidate escalation chains -> Table 6 numbers
  2) writes the per-comment oracle (cheapest correct tier) -> router training

Run AFTER all five paper-train jobs finished:
  MLFLOW_TRACKING_URI=http://<host>:30050 python model/cascade_eval_paper.py
Outputs in calib_results/: cascade_sweep.csv, tier_predictions_calib.csv,
router_oracle_calib.csv
"""
import os
import re
import numpy as np
import pandas as pd
import mlflow

HERE = os.path.dirname(os.path.abspath(__file__))
CALIB = os.path.join(HERE, "dataset", "paper_splits", "calib_2400.csv")
OUTDIR = os.path.join(HERE, "..", "calib_results")
os.makedirs(OUTDIR, exist_ok=True)

TIERS = ["basic", "standard", "pro", "premium", "vip"]
LABELS = {"negative": 0, "neutral": 1, "positive": 2}
TAUS = [0.50, 0.60, 0.70, 0.80, 0.90, 0.95]
# candidate escalation chains to compare (decided by the new Table 2 ladder)
CHAINS = {
    "basic-pro-vip (paper v1)": ["basic", "pro", "vip"],
    "basic-standard-vip": ["basic", "standard", "vip"],
    "standard-vip": ["standard", "vip"],
    "basic-pro-premium-vip (code)": ["basic", "pro", "premium", "vip"],
}


def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\S+|https\S+", '', text, flags=re.MULTILINE)
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    return re.sub(r'\s+', ' ', text).strip()


df = pd.read_csv(CALIB)
df["clean_text"] = df["text"].apply(clean_text)
y = df["sentiment"].map(LABELS).values
X = df["clean_text"].values
print(f"calib set: {len(df)} rows")

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI",
                                  "http://18.139.231.37:30050"))

pred, conf = {}, {}
for tier in TIERS:
    name = f"Sentiment_{tier.capitalize()}_Model"
    uri = f"models:/{name}/latest"
    print(f"loading {uri} ...", flush=True)
    if tier == "vip":
        import torch
        from transformers import AutoTokenizer
        model = mlflow.pytorch.load_model(uri, map_location="cpu")
        tok = AutoTokenizer.from_pretrained("distilbert-base-uncased")
        model.eval()
        probs = []
        with torch.no_grad():
            for i in range(0, len(X), 64):
                enc = tok(list(X[i:i+64]), truncation=True, padding=True,
                          max_length=128, return_tensors="pt")
                logits = model(**enc).logits
                probs.append(torch.softmax(logits, dim=1).numpy())
        P = np.vstack(probs)
    else:
        skm = mlflow.sklearn.load_model(uri)
        P = skm.predict_proba(X)
    pred[tier] = P.argmax(axis=1)
    conf[tier] = P.max(axis=1)
    acc = (pred[tier] == y).mean()
    print(f"  {tier}: calib acc={acc:.4f}", flush=True)

# per-comment tier predictions (for router training + audits)
out = pd.DataFrame({"text": df["text"], "label": y})
for t in TIERS:
    out[f"pred_{t}"] = pred[t]
    out[f"conf_{t}"] = np.round(conf[t], 4)
out.to_csv(os.path.join(OUTDIR, "tier_predictions_calib.csv"), index=False)

# router oracle: cheapest tier that classifies the comment correctly
oracle = []
for i in range(len(y)):
    tier = next((t for t in TIERS if pred[t][i] == y[i]), "vip")
    oracle.append(tier)
out["oracle_tier"] = oracle
out[["text", "label", "oracle_tier"]].to_csv(
    os.path.join(OUTDIR, "router_oracle_calib.csv"), index=False)
print("\noracle distribution:")
print(pd.Series(oracle).value_counts().to_string())

# cascade simulation
rows = []
for chain_name, chain in CHAINS.items():
    for tau in TAUS:
        served_tier = np.empty(len(y), dtype=object)
        served_pred = np.empty(len(y), dtype=int)
        for i in range(len(y)):
            for t in chain:
                if conf[t][i] >= tau or t == chain[-1]:
                    served_tier[i] = t
                    served_pred[i] = pred[t][i]
                    break
        kept_mask = served_tier != chain[-1]  # answered below the top tier
        esc_rate = 1.0 - kept_mask.mean()
        kept_acc = (served_pred[kept_mask] == y[kept_mask]).mean() if kept_mask.any() else float("nan")
        e2e_acc = (served_pred == y).mean()
        rows.append(dict(chain=chain_name, tau=tau,
                         escalation_rate=round(esc_rate, 4),
                         kept_on_cheap=round(kept_mask.mean(), 4),
                         kept_answer_acc=round(kept_acc, 4),
                         end_to_end_acc=round(e2e_acc, 4)))
        print(f"{chain_name} tau={tau}: esc={esc_rate:.3f} "
              f"kept_acc={kept_acc:.4f} e2e={e2e_acc:.4f}", flush=True)

pd.DataFrame(rows).to_csv(os.path.join(OUTDIR, "cascade_sweep.csv"), index=False)
print("\nwrote calib_results/cascade_sweep.csv")

# persist results as MLflow artifacts so they can be pulled from anywhere
mlflow.set_experiment("Paper_Cascade_Eval")
with mlflow.start_run(run_name="cascade_sweep_calib2400"):
    for f in ("cascade_sweep.csv", "tier_predictions_calib.csv",
              "router_oracle_calib.csv"):
        mlflow.log_artifact(os.path.join(OUTDIR, f))
print("artifacts logged to MLflow experiment Paper_Cascade_Eval")
