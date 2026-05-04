# Deployment artifact manifest

- Generated at: `2026-03-29 07:29:54 UTC`
- Train dataset source: `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- Sentiment deploy model source: `models/benchmarks/google_play_gold_v3_progress/lr/sentiment/model.joblib`
- User-need deploy model source: `models/benchmarks/google_play_gold_v5_sentiment500/svm/user_need/model.joblib`
- Benchmark report source: `reports/deployment_hybrid_selection_2026-03-29.md`
- Finalization report source: `reports/google_play_reviews_finalization_v5_sentiment500.md`

## Selected deploy models

- Sentiment: `TF-IDF + Logistic Regression (v3_progress)`
- User need: `TF-IDF + LinearSVM (v5_sentiment500)`

## Notes

- Thu muc nay chua artifact de trich xuat/deploy nhanh.
- Thu muc `deployment/current/` chi giu ban moi nhat.
- Ban truoc do se duoc luu trong `deployment/releases/` khi cap nhat artifact.
- Khi co benchmark moi, chay lai `scripts/sync_deployment_artifacts.py` de cap nhat.
