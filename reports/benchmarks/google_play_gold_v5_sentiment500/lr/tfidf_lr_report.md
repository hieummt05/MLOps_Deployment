# Baseline TF-IDF + Logistic Regression

- Input dataset: `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LogisticRegression`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `12392`
- Used rows: `12392`
- Label counts: `{'negative': 7194, 'positive': 4621, 'neutral': 577}`
- Train size: `9914`
- Test size: `2478`
- Accuracy: `0.8119`
- Macro-F1: `0.6518`
- Weighted-F1: `0.8289`
- Metrics JSON: `reports/benchmarks/google_play_gold_v5_sentiment500/lr/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v5_sentiment500/lr/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `12392`
- Used rows: `12392`
- Label counts: `{'other': 7313, 'bug_report': 2130, 'service_complaint': 2377, 'support_need': 135, 'feature_request': 437}`
- Train size: `9914`
- Test size: `2478`
- Accuracy: `0.8374`
- Macro-F1: `0.7780`
- Weighted-F1: `0.8407`
- Metrics JSON: `reports/benchmarks/google_play_gold_v5_sentiment500/lr/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v5_sentiment500/lr/user_need_predictions.csv`

