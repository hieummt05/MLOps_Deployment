"""Create frozen paper splits from the cleaned 150k pool.

Outputs (all under model/dataset/paper_splits/):
  test_15003.csv  - frozen shared test set, stratified (NEVER used for training)
  calib_2400.csv  - cascade-threshold calibration set, disjoint from test & train
  train_15k.csv   - the single 15,000-sample class-balanced training subset
                    shared by ALL five tiers (equal-sample-size retrain)

Deterministic: seed 42 everywhere.
"""
import os
import pandas as pd
from sklearn.model_selection import train_test_split

SEED = 42
HERE = os.path.dirname(os.path.abspath(__file__))
POOL = os.path.join(HERE, "..", "..", "..", "dataset_final",
                    "sentiment_dataset_150k_clean.csv")

df = pd.read_csv(POOL)
df = df[df["sentiment"].isin(["positive", "negative", "neutral"])].copy()
df = df.drop_duplicates(subset="text").reset_index(drop=True)
print(f"Pool after dedup: {len(df)}")
print(df["sentiment"].value_counts().to_string(), "\n")

# 1) frozen shared test set (stratified, exact 15,003)
rest, test = train_test_split(df, test_size=15003, stratify=df["sentiment"],
                              random_state=SEED)
# 2) calibration set for cascade threshold tau (stratified, 2,400)
rest, calib = train_test_split(rest, test_size=2400, stratify=rest["sentiment"],
                               random_state=SEED)
# 3) one class-balanced 15k training subset shared by every tier
train = (rest.groupby("sentiment", group_keys=False)
             .apply(lambda g: g.sample(5000, random_state=SEED)))
train = train.sample(frac=1, random_state=SEED).reset_index(drop=True)

for name, part in [("test_15003", test), ("calib_2400", calib),
                   ("train_15k", train)]:
    out = os.path.join(HERE, f"{name}.csv")
    part.to_csv(out, index=False)
    print(f"{name}: {len(part)} rows -> {out}")
    print(part["sentiment"].value_counts().to_string(), "\n")

# safety: no leakage between splits
t, c, tr = set(test["text"]), set(calib["text"]), set(train["text"])
assert not (t & c) and not (t & tr) and not (c & tr), "LEAKAGE DETECTED"
print("No overlap between splits. OK.")
