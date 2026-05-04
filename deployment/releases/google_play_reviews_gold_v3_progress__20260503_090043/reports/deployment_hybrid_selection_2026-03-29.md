# Bao cao chon artifact deploy hybrid

- Thoi diem chot: `2026-03-29`
- Muc tieu: chon artifact deploy som, uu tien model tot nhat cho tung task thay vi ep dung chung mot checkpoint

## Lua chon

- Dataset tham chieu cho artifact hien tai:
  - `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- Sentiment model deploy:
  - `models/benchmarks/google_play_gold_v3_progress/lr/sentiment/model.joblib`
- User_need model deploy:
  - `models/benchmarks/google_play_gold_v5_sentiment500/svm/user_need/model.joblib`

## Ly do chon

- `sentiment`
  - checkpoint `v3_progress` voi `TF-IDF + Logistic Regression` dat `macro_f1 = 0.6674`
  - checkpoint `v5_sentiment500` chi dat `macro_f1 = 0.6518`
  - vi vay khong co ly do de thay sentiment model cu

- `user_need`
  - checkpoint `v5_sentiment500` voi `TF-IDF + LinearSVM` dat `macro_f1 = 0.8229`
  - checkpoint `v3_progress` chi dat `macro_f1 = 0.8004`
  - vi vay nen nang cap user_need model len ban moi

## Ket luan

- Day la mot ban deploy `hybrid`
- `sentiment` giu ban tot nhat o `v3_progress`
- `user_need` nang cap len ban tot nhat o `v5_sentiment500`
- Cach chon nay phu hop khi can deploy som nhung van muon toi uu ket qua theo tung task

## Nguon doi chieu

- `reports/benchmarks/google_play_gold_v3_progress/comparison.md`
- `reports/benchmarks/google_play_gold_v5_sentiment500/comparison.md`
- `reports/google_play_reviews_finalization_v5_sentiment500.md`
