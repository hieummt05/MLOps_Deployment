# Baseline TF-IDF + Logistic Regression

- Input dataset: `data/processed/google_play_reviews_gold_v3_progress.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LogisticRegression`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `10892`
- Used rows: `10892`
- Label counts: `{'negative': 5878, 'positive': 4474, 'neutral': 540}`
- Train size: `8714`
- Test size: `2178`
- Accuracy: `0.8214`
- Macro-F1: `0.6674`
- Weighted-F1: `0.8371`
- Metrics JSON: `reports/benchmarks/google_play_gold_v3_progress/lr/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v3_progress/lr/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `10892`
- Used rows: `10892`
- Label counts: `{'other': 6260, 'bug_report': 2038, 'service_complaint': 2146, 'support_need': 103, 'feature_request': 345}`
- Train size: `8714`
- Test size: `2178`
- Accuracy: `0.8742`
- Macro-F1: `0.7898`
- Weighted-F1: `0.8759`
- Metrics JSON: `reports/benchmarks/google_play_gold_v3_progress/lr/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v3_progress/lr/user_need_predictions.csv`

