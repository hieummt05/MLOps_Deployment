# Bao cao benchmark model

- Experiment: `google_play_gold_v4_priority1000`
- Input dataset: `data/processed/google_play_reviews_gold_v4_priority1000.csv`
- So model da chay: `2`

## Task: `sentiment`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8200 | 0.6450 | 0.8356 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.8474 | 0.6508 | 0.8457 | best_macro_f1 |

## Task: `user_need`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8478 | 0.7826 | 0.8511 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.8705 | 0.8195 | 0.8712 | best_macro_f1 |

## File dau ra

- `TF-IDF + Logistic Regression` log: `reports/benchmarks/google_play_gold_v4_priority1000/lr.log`
- `TF-IDF + Logistic Regression` report dir: `reports/benchmarks/google_play_gold_v4_priority1000/lr`
- `TF-IDF + LinearSVM` log: `reports/benchmarks/google_play_gold_v4_priority1000/svm.log`
- `TF-IDF + LinearSVM` report dir: `reports/benchmarks/google_play_gold_v4_priority1000/svm`
