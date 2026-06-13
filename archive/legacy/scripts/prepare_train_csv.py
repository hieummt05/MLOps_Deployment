"""Convert gold-labeled review csv -> train.py-ready csv (text,label)."""
import argparse
from pathlib import Path

import pandas as pd

LABEL_MAP = {"negative": 0, "positive": 1}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--src",
        default="deployment/current/datasets/google_play_reviews_gold_v3_progress.csv",
    )
    parser.add_argument("--dst", default="model/dataset/spotify_reviews_train.csv")
    parser.add_argument("--text-col", default="cleaned_text")
    parser.add_argument("--label-col", default="final_sentiment")
    args = parser.parse_args()

    df = pd.read_csv(args.src)
    df = df[[args.text_col, args.label_col]].dropna()
    df = df[df[args.label_col].isin(LABEL_MAP)]
    out = pd.DataFrame({
        "text": df[args.text_col].astype(str),
        "label": df[args.label_col].map(LABEL_MAP).astype(int),
    })

    Path(args.dst).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.dst, index=False)
    print(f"wrote {len(out)} rows -> {args.dst}")
    print(out["label"].value_counts().to_dict())


if __name__ == "__main__":
    main()
