#!/usr/bin/env python3
"""Audit label quality of dataset_final/sentiment_dataset_150k.csv.

No external ground truth exists, so we use two complementary signals:
  1. Confident model disagreement: out-of-fold (cross_val) predictions where the
     model's predicted class differs from the given label AND the model is highly
     confident (>= CONF). These are strong mislabel candidates.
  2. Lexicon contradiction: comments containing unambiguous polarity words whose
     given label has the opposite polarity (e.g. "excellent" labelled negative).

Run from host .mlops-venv (sklearn 1.7.2):
    .mlops-venv/bin/python scripts/audit_label_quality.py
"""
import re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_predict

DATA = "dataset_final/sentiment_dataset_150k.csv"
LABELS = ["negative", "neutral", "positive"]
L2I = {l: i for i, l in enumerate(LABELS)}
CONF = 0.80

POS_WORDS = {"love", "loved", "excellent", "awesome", "fantastic", "amazing", "perfect", "wonderful", "great", "best"}
NEG_WORDS = {"hate", "hated", "terrible", "awful", "horrible", "worst", "useless", "garbage", "disgusting", "trash"}


def clean(v):
    if not isinstance(v, str):
        return ""
    t = v.lower()
    t = re.sub(r"http\S+|www\S+|https\S+", " ", t)
    t = re.sub(r"[^a-zA-Z\s']", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    df = pd.read_csv(DATA).dropna(subset=["text", "sentiment"])
    df["sentiment"] = df["sentiment"].astype(str).str.lower().str.strip()
    df = df[df["sentiment"].isin(LABELS)].reset_index(drop=True)
    df["clean"] = df["text"].map(clean)
    df = df[df["clean"] != ""].reset_index(drop=True)
    y = df["sentiment"].map(L2I).to_numpy()
    n = len(df)
    print(f"rows audited: {n}")
    print("label dist:", df["sentiment"].value_counts().to_dict())

    # --- signal 1: confident OOF disagreement ---
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1500, class_weight="balanced", n_jobs=4, solver="lbfgs")),
    ])
    print("\nrunning 3-fold cross_val_predict (proba)... (a few minutes)")
    proba = cross_val_predict(pipe, df["clean"], y, cv=3, method="predict_proba", n_jobs=1)
    pred = proba.argmax(1)
    conf = proba.max(1)
    disagree = pred != y
    suspect = disagree & (conf >= CONF)
    print(f"\n=== signal 1: confident disagreement (conf>={CONF}) ===")
    print(f"  model OOF accuracy: {(~disagree).mean():.4f}")
    print(f"  disagreements:        {disagree.sum():6d} ({disagree.mean()*100:.1f}%)")
    print(f"  SUSPECTED MISLABELS:  {suspect.sum():6d} ({suspect.mean()*100:.1f}%)  <- confident & contradicts label")
    print("  suspect breakdown (given_label -> model_says):")
    for gi, g in enumerate(LABELS):
        for pi, p in enumerate(LABELS):
            if gi == pi:
                continue
            c = int(((y == gi) & (pred == pi) & (conf >= CONF)).sum())
            if c:
                print(f"    {g:8} -> {p:8}: {c}")
    print("  examples (given -> model_says @conf):")
    idx = np.where(suspect)[0]
    rng = np.random.default_rng(42)
    for i in rng.choice(idx, size=min(10, len(idx)), replace=False):
        print(f'    [{LABELS[y[i]]:8} -> {LABELS[pred[i]]:8} @{conf[i]*100:.0f}%] "{df["text"].iloc[i][:70]}"')

    # --- signal 2: lexicon contradiction ---
    print(f"\n=== signal 2: lexicon contradiction ===")
    toks = df["clean"].str.split()
    has_pos = toks.map(lambda ws: bool(POS_WORDS.intersection(ws)))
    has_neg = toks.map(lambda ws: bool(NEG_WORDS.intersection(ws)))
    pos_as_neg = (has_pos & ~has_neg & (df["sentiment"] == "negative")).sum()
    neg_as_pos = (has_neg & ~has_pos & (df["sentiment"] == "positive")).sum()
    pos_total = (has_pos & ~has_neg).sum()
    neg_total = (has_neg & ~has_pos).sum()
    print(f"  strong-POSITIVE-word comments labelled NEGATIVE: {pos_as_neg}/{pos_total} ({pos_as_neg/max(pos_total,1)*100:.1f}%)")
    print(f"  strong-NEGATIVE-word comments labelled POSITIVE: {neg_as_pos}/{neg_total} ({neg_as_pos/max(neg_total,1)*100:.1f}%)")


if __name__ == "__main__":
    main()
