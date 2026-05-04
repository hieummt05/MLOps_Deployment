# Baseline TF-IDF + LinearSVM

- Input dataset: `data/processed/google_play_reviews_gold_v3_progress.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LinearSVC`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `10892`
- Used rows: `10892`
- Label counts: `{'negative': 5878, 'positive': 4474, 'neutral': 540}`
- Train size: `8714`
- Test size: `2178`
- Accuracy: `0.8499`
- Macro-F1: `0.6648`
- Weighted-F1: `0.8494`
- Metrics JSON: `reports/benchmarks/google_play_gold_v3_progress/svm/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v3_progress/svm/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `10892`
- Used rows: `10892`
- Label counts: `{'other': 6260, 'bug_report': 2038, 'service_complaint': 2146, 'support_need': 103, 'feature_request': 345}`
- Train size: `8714`
- Test size: `2178`
- Accuracy: `0.9004`
- Macro-F1: `0.8004`
- Weighted-F1: `0.8998`
- Metrics JSON: `reports/benchmarks/google_play_gold_v3_progress/svm/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v3_progress/svm/user_need_predictions.csv`

