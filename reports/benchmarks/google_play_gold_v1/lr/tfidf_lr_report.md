# Baseline TF-IDF + Logistic Regression

- Input dataset: `data/processed/google_play_reviews_gold.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LogisticRegression`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `2463`
- Used rows: `2463`
- Label counts: `{'negative': 1073, 'positive': 1243, 'neutral': 147}`
- Train size: `1970`
- Test size: `493`
- Accuracy: `0.8702`
- Macro-F1: `0.7220`
- Weighted-F1: `0.8768`
- Metrics JSON: `reports/benchmarks/google_play_gold_v1/lr/sentiment_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v1/lr/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `2463`
- Used rows: `2463`
- Label counts: `{'service_complaint': 419, 'bug_report': 577, 'other': 1347, 'support_need': 36, 'feature_request': 84}`
- Train size: `1970`
- Test size: `493`
- Accuracy: `0.9209`
- Macro-F1: `0.7162`
- Weighted-F1: `0.9148`
- Metrics JSON: `reports/benchmarks/google_play_gold_v1/lr/user_need_metrics.json`
- Predictions CSV: `reports/benchmarks/google_play_gold_v1/lr/user_need_predictions.csv`

