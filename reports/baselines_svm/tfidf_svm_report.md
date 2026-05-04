# Baseline TF-IDF + LinearSVM

- Input dataset: `data/processed/momo_dataset_gold.csv`
- Text column: `cleaned_text`
- Model: `TfidfVectorizer(1,2) + LinearSVC`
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
- Metrics JSON: `reports/baselines_svm/sentiment_metrics.json`
- Predictions CSV: `reports/baselines_svm/sentiment_predictions.csv`

## Task: `user_need`

- Status: `trained`
- Total rows: `194`
- Used rows: `194`
- Label counts: `{'bug_report': 30, 'other': 125, 'service_complaint': 29, 'feature_request': 8, 'support_need': 2}`
- Train size: `155`
- Test size: `39`
- Accuracy: `0.7692`
- Macro-F1: `0.6585`
- Weighted-F1: `0.7518`
- Metrics JSON: `reports/baselines_svm/user_need_metrics.json`
- Predictions CSV: `reports/baselines_svm/user_need_predictions.csv`

