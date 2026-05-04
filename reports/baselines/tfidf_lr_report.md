# Baseline TF-IDF + Logistic Regression

- Input dataset: `data/processed/momo_dataset_gold.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LogisticRegression`
- Split: `train_test_split(stratified, random_state=42)`

## Task: `sentiment`

- Status: `trained`
- Total rows: `194`
- Used rows: `193`
- Removed labels: `{'neutral': 1}`
- Label counts: `{'negative': 136, 'positive': 57}`
- Train size: `154`
- Test size: `39`
- Accuracy: `0.9744`
- Macro-F1: `0.9692`
- Weighted-F1: `0.9740`
- Metrics JSON: `reports/baselines/sentiment_metrics.json`
- Predictions CSV: `reports/baselines/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `194`
- Used rows: `194`
- Label counts: `{'bug_report': 30, 'other': 125, 'service_complaint': 29, 'feature_request': 8, 'support_need': 2}`
- Train size: `155`
- Test size: `39`
- Accuracy: `0.8205`
- Macro-F1: `0.7331`
- Weighted-F1: `0.8137`
- Metrics JSON: `reports/baselines/user_need_metrics.json`
- Predictions CSV: `reports/baselines/user_need_predictions.csv`

