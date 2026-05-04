# Bao cao benchmark model

- Experiment: `google_play_gold_v5_sentiment500`
- Input dataset: `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- So model da chay: `2`

## Task: `sentiment`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8119 | 0.6518 | 0.8289 | best_macro_f1 |
| `TF-IDF + LinearSVM` | `trained` | 0.8374 | 0.6317 | 0.8374 |  |

## Task: `user_need`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8374 | 0.7780 | 0.8407 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.8688 | 0.8229 | 0.8697 | best_macro_f1 |

## File dau ra

- `TF-IDF + Logistic Regression` log: `reports/benchmarks/google_play_gold_v5_sentiment500/lr.log`
- `TF-IDF + Logistic Regression` report dir: `reports/benchmarks/google_play_gold_v5_sentiment500/lr`
- `TF-IDF + LinearSVM` log: `reports/benchmarks/google_play_gold_v5_sentiment500/svm.log`
- `TF-IDF + LinearSVM` report dir: `reports/benchmarks/google_play_gold_v5_sentiment500/svm`
