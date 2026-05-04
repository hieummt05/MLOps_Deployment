# Bao cao benchmark model

- Experiment: `google_play_gold_v3_progress`
- Input dataset: `data/processed/google_play_reviews_gold_v3_progress.csv`
- So model da chay: `2`

## Task: `sentiment`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8214 | 0.6674 | 0.8371 | best_macro_f1 |
| `TF-IDF + LinearSVM` | `trained` | 0.8499 | 0.6648 | 0.8494 |  |

## Task: `user_need`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8742 | 0.7898 | 0.8759 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.9004 | 0.8004 | 0.8998 | best_macro_f1 |

## File dau ra

- `TF-IDF + Logistic Regression` log: `reports/benchmarks/google_play_gold_v3_progress/lr.log`
- `TF-IDF + Logistic Regression` report dir: `reports/benchmarks/google_play_gold_v3_progress/lr`
- `TF-IDF + LinearSVM` log: `reports/benchmarks/google_play_gold_v3_progress/svm.log`
- `TF-IDF + LinearSVM` report dir: `reports/benchmarks/google_play_gold_v3_progress/svm`
