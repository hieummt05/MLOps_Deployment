# Baseline TF-IDF + LinearSVM

- Input dataset: `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LinearSVC`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `12392`
- Used rows: `12392`
- Label counts: `{'negative': 7194, 'positive': 4621, 'neutral': 577}`
- Train size: `9914`
- Test size: `2478`
- Accuracy: `0.8374`
- Macro-F1: `0.6317`
- Weighted-F1: `0.8374`
- Metrics JSON: `reports/benchmarks/google_play_gold_v5_sentiment500/svm/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v5_sentiment500/svm/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `12392`
- Used rows: `12392`
- Label counts: `{'other': 7313, 'bug_report': 2130, 'service_complaint': 2377, 'support_need': 135, 'feature_request': 437}`
- Train size: `9914`
- Test size: `2478`
- Accuracy: `0.8688`
- Macro-F1: `0.8229`
- Weighted-F1: `0.8697`
- Metrics JSON: `reports/benchmarks/google_play_gold_v5_sentiment500/svm/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v5_sentiment500/svm/user_need_predictions.csv`

