# Deployment artifact manifest

- Generated at: `2026-05-03 09:00:43 UTC`
- Train dataset source: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/data/processed/google_play_reviews_gold_v3_progress.csv`
- Sentiment deploy model source: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/models/benchmarks/google_play_gold_v3_progress/lr/sentiment/model.joblib`
- User-need deploy model source: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/models/benchmarks/google_play_gold_v3_progress/svm/user_need/model.joblib`
- Benchmark report source: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/reports/benchmarks/google_play_gold_v3_progress/comparison.md`
- Finalization report source: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/reports/google_play_reviews_finalization_v3_progress.md`

## Selected deploy models

- Sentiment: `TF-IDF + Logistic Regression`
- User need: `TF-IDF + LinearSVM`

## Notes

- Thu muc nay chua artifact de trich xuat/deploy nhanh.
- Thu muc `deployment/current/` chi giu ban moi nhat.
- Ban truoc do se duoc luu trong `deployment/releases/` khi cap nhat artifact.
- Khi co benchmark moi, chay lai `scripts/sync_deployment_artifacts.py` de cap nhat.
