# Bao cao benchmark model

- Experiment: `google_play_gold_v1`
- Input dataset: `data/processed/google_play_reviews_gold.csv`
- So model da chay: `3`

## Task: `sentiment`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.8702 | 0.7220 | 0.8768 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.9067 | 0.7256 | 0.8990 | best_macro_f1 |
| `TF-IDF + MLP` | `failed` | - | - | - | /home/administrator/HK2_2025-2026/Đồ án chuyên ngành/.mlops-venv/bin/python: can't open file '/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/scripts/train_baseline_mlp.py': [Errno 2] No such file or directory |

## Task: `user_need`

| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | `trained` | 0.9209 | 0.7162 | 0.9148 |  |
| `TF-IDF + LinearSVM` | `trained` | 0.9270 | 0.7613 | 0.9224 | best_macro_f1 |
| `TF-IDF + MLP` | `failed` | - | - | - | /home/administrator/HK2_2025-2026/Đồ án chuyên ngành/.mlops-venv/bin/python: can't open file '/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/scripts/train_baseline_mlp.py': [Errno 2] No such file or directory |

## File dau ra

- `TF-IDF + Logistic Regression` log: `reports/benchmarks/google_play_gold_v1/lr.log`
- `TF-IDF + Logistic Regression` report dir: `reports/benchmarks/google_play_gold_v1/lr`
- `TF-IDF + LinearSVM` log: `reports/benchmarks/google_play_gold_v1/svm.log`
- `TF-IDF + LinearSVM` report dir: `reports/benchmarks/google_play_gold_v1/svm`
- `TF-IDF + MLP` log: `reports/benchmarks/google_play_gold_v1/mlp.log`
- `TF-IDF + MLP` report dir: `reports/benchmarks/google_play_gold_v1/mlp`
