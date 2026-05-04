# Baseline TF-IDF + LinearSVM

- Input dataset: `data/processed/google_play_reviews_gold_v3_partial.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LinearSVC`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `10721`
- Used rows: `10721`
- Label counts: `{'negative': 5800, 'positive': 4387, 'neutral': 534}`
- Train size: `8577`
- Test size: `2144`
- Accuracy: `0.8531`
- Macro-F1: `0.6766`
- Weighted-F1: `0.8539`
- Metrics JSON: `reports/benchmarks/google_play_gold_v3_partial/svm/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v3_partial/svm/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `10721`
- Used rows: `10721`
- Label counts: `{'other': 6197, 'bug_report': 2001, 'service_complaint': 2087, 'support_need': 100, 'feature_request': 336}`
- Train size: `8577`
- Test size: `2144`
- Accuracy: `0.9035`
- Macro-F1: `0.8305`
- Weighted-F1: `0.9034`
- Metrics JSON: `reports/benchmarks/google_play_gold_v3_partial/svm/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v3_partial/svm/user_need_predictions.csv`

