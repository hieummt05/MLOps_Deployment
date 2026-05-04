# Bao cao tuan 3

- Bao cao docx: `reports/weekly/tuan_3/Content (2).docx`
- Dataset checkpoint dung trong bao cao: `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- Benchmark moi nhat: `reports/benchmarks/google_play_gold_v5_sentiment500/comparison.md`
- Benchmark sentiment tot nhat toan repository: `reports/benchmarks/google_play_gold_v3_progress/comparison.md`

## Ket luan nhanh

- Corpus raw hien tai: `16000` dong
- Gold dataset hien tai: `12392` dong
- Trong gold: `5159 manual_keep`, `7233 auto_keep`
- Pending review trong queue: `3530` dong
- Best sentiment toan repository: `v3_progress + TF-IDF + Logistic Regression`, macro-F1 `0.6674`
- Best user_need hien tai: `v5_sentiment500 + TF-IDF + LinearSVM`, macro-F1 `0.8229`
- Bao cao da bo sung bang so sanh `LR vs SVM`, giai thich class imbalance, mo ta quy trinh gan nhan ban tu dong, va lien he voi pipeline MLOps/GitOps/Kubernetes
- Anh MLflow va Evidently trong bao cao duoc dung de minh hoa buoc tich hop tracking/monitoring, khong phai nguon benchmark chinh
