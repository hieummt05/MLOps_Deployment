# Bao cao benchmark model

- Experiment: `google_play_gold_v3_partial`
- Input dataset: `data/processed/google_play_reviews_gold_v3_partial.csv`
- So model da chay: `2`

## Task: `sentiment`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8256 | 0.6847 | 0.8432 | best_macro_f1 |
| `TF-IDF + LinearSVM` | `trained` | 0.8531 | 0.6766 | 0.8539 |  |

## Task: `user_need`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8759 | 0.7885 | 0.8778 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.9035 | 0.8305 | 0.9034 | best_macro_f1 |

## File dau ra

- `TF-IDF + Logistic Regression` log: `reports/benchmarks/google_play_gold_v3_partial/lr.log`
- `TF-IDF + Logistic Regression` report dir: `reports/benchmarks/google_play_gold_v3_partial/lr`
- `TF-IDF + LinearSVM` log: `reports/benchmarks/google_play_gold_v3_partial/svm.log`
- `TF-IDF + LinearSVM` report dir: `reports/benchmarks/google_play_gold_v3_partial/svm`
