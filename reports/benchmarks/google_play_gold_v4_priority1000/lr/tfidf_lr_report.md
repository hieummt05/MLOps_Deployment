# Baseline TF-IDF + Logistic Regression

- Input dataset: `data/processed/google_play_reviews_gold_v4_priority1000.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LogisticRegression`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `11892`
- Used rows: `11892`
- Label counts: `{'negative': 6793, 'positive': 4536, 'neutral': 563}`
- Train size: `9514`
- Test size: `2378`
- Accuracy: `0.8200`
- Macro-F1: `0.6450`
- Weighted-F1: `0.8356`
- Metrics JSON: `reports/benchmarks/google_play_gold_v4_priority1000/lr/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v4_priority1000/lr/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `11892`
- Used rows: `11892`
- Label counts: `{'other': 6842, 'bug_report': 2130, 'service_complaint': 2348, 'support_need': 135, 'feature_request': 437}`
- Train size: `9514`
- Test size: `2378`
- Accuracy: `0.8478`
- Macro-F1: `0.7826`
- Weighted-F1: `0.8511`
- Metrics JSON: `reports/benchmarks/google_play_gold_v4_priority1000/lr/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v4_priority1000/lr/user_need_predictions.csv`

