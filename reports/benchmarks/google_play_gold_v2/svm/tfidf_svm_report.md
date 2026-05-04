# Baseline TF-IDF + LinearSVM

- Input dataset: `data/processed/google_play_reviews_gold_v2.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LinearSVC`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `5951`
- Used rows: `5951`
- Label counts: `{'negative': 4442, 'positive': 1348, 'neutral': 161}`
- Train size: `4761`
- Test size: `1190`
- Accuracy: `0.9050`
- Macro-F1: `0.6403`
- Weighted-F1: `0.8985`
- Metrics JSON: `reports/benchmarks/google_play_gold_v2/svm/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v2/svm/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `5951`
- Used rows: `5951`
- Label counts: `{'other': 2940, 'bug_report': 1506, 'service_complaint': 1328, 'support_need': 61, 'feature_request': 116}`
- Train size: `4761`
- Test size: `1190`
- Accuracy: `0.8655`
- Macro-F1: `0.7484`
- Weighted-F1: `0.8645`
- Metrics JSON: `reports/benchmarks/google_play_gold_v2/svm/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v2/svm/user_need_predictions.csv`

