"""Build reference dataset cho Evidently từ gold dataset Tuần 3.

Output: parquet 3 cột (text, prediction, score) — khớp với schema event mà
collector nhận từ backend. Chạy 1 lần, upload vào ConfigMap hoặc PVC.

    .mlops-venv/bin/python evidently-service/build_reference.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import pandas as pd

DEFAULT_GOLD = "data/processed/google_play_reviews_gold_v5_sentiment500.csv"
DEFAULT_MODEL = "deployment/current/models/sentiment/model.joblib"
DEFAULT_OUT = "evidently-service/reference.parquet"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", default=DEFAULT_GOLD)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--limit", type=int, default=500, help="Số dòng tối đa cho reference")
    args = parser.parse_args()

    df = pd.read_csv(args.gold)
    text_col = next((c for c in ["text", "cleaned_text", "raw_text"] if c in df.columns), None)
    if text_col is None:
        raise ValueError(f"Không tìm thấy cột text/cleaned_text/raw_text trong: {list(df.columns)}")
    df = df.dropna(subset=[text_col]).head(args.limit).reset_index(drop=True).rename(columns={text_col: "text"})

    print(f"Loading model: {args.model}")
    model = joblib.load(args.model)

    print(f"Predicting {len(df)} dòng…")
    proba = model.predict_proba(df["text"].tolist())
    classes = list(getattr(model, "classes_", []))

    rows = []
    for i, p in enumerate(proba):
        idx = int(p.argmax())
        rows.append({
            "text": df["text"].iloc[i],
            "prediction": str(classes[idx]) if classes else str(idx),
            "score": float(p[idx]),
        })

    out = pd.DataFrame(rows)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(out_path)

    print(f"Saved {len(out)} dòng → {out_path}")
    print(f"  size: {out_path.stat().st_size / 1024:.1f} KB")
    print(f"  cols: {list(out.columns)}")
    print(f"  label distribution:\n{out['prediction'].value_counts()}")


if __name__ == "__main__":
    main()
