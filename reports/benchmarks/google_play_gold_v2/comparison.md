# Bao cao benchmark model

- Experiment: `google_play_gold_v2`
- Input dataset: `data/processed/google_play_reviews_gold_v2.csv`
- So model da chay: `2`

## Task: `sentiment`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8773 | 0.6431 | 0.8863 | best_macro_f1 |
| `TF-IDF + LinearSVM` | `trained` | 0.9050 | 0.6403 | 0.8985 |  |

## Task: `user_need`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8277 | 0.7259 | 0.8291 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.8655 | 0.7484 | 0.8645 | best_macro_f1 |

## File dau ra

- `TF-IDF + Logistic Regression` log: `reports/benchmarks/google_play_gold_v2/lr.log`
- `TF-IDF + Logistic Regression` report dir: `reports/benchmarks/google_play_gold_v2/lr`
- `TF-IDF + LinearSVM` log: `reports/benchmarks/google_play_gold_v2/svm.log`
- `TF-IDF + LinearSVM` report dir: `reports/benchmarks/google_play_gold_v2/svm`
