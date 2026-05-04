# Khoi dong du an

Du an nay hien dang o giai doan xac dinh du lieu va quy trinh gan nhan cho bai toan:

- phan loai cam xuc binh luan tieng Viet
- phat hien nhu cau nguoi dung tu binh luan

## Thu muc hien tai

- `docs/annotation_guideline.md`: quy tac gan nhan
- `docs/labels.md`: dinh nghia ngan gon cua cac nhan
- `docs/pilot_checklist.md`: checklist de hoan thanh vong pilot
- `docs/momo_dataset_plan.md`: ke hoach dung review app MoMo lam bo du lieu pilot
- `docs/momo_label_examples.md`: vi du gan nhan theo domain MoMo
- `docs/baseline_training.md`: huong dan train baseline TF-IDF + Logistic Regression
- `data/raw/`: du lieu goc
- `data/interim/`: du lieu sau lam sach ban dau
- `data/processed/`: du lieu san sang huan luyen
- `annotations/`: file gan nhan thu cong
- `reports/`: tong hop thong ke va nhan xet
- `scripts/fetch_momo_reviews.py`: script lay review MoMo tu Google Play
- `scripts/fetch_google_play_corpus.py`: script lay review that tu nhieu app Google Play o quy mo lon hon
- `scripts/auto_label_momo_dataset.py`: script auto-label va thong ke nhan
- `scripts/build_review_queue.py`: script tach cac dong can review thu cong
- `scripts/finalize_momo_dataset.py`: script hop nhat sua tay thanh bo du lieu cuoi
- `scripts/train_baseline_lr.py`: script train baseline co dien cho sentiment va user_need
- `scripts/train_baseline_svm.py`: script train baseline TF-IDF + LinearSVM
- `scripts/run_model_benchmarks.py`: script train lai nhieu model tren cung 1 dataset va xuat bao cao so sanh
- `scripts/compare_baselines.py`: script tao bao cao so sanh baseline
- `scripts/generate_baseline_figures.py`: script tao confusion matrix va bang tong hop ket qua
- `scripts/log_experiments_to_mlflow.py`: script log metrics/model files len MLflow
- `scripts/push_predictions_to_evidently.py`: script dua ket qua prediction vao Evidently workspace

## Bo du lieu pilot hien co

Du an da co san bo du lieu pilot cho app `MoMo`:

- `data/raw/momo_google_play_reviews.csv`: review da loc va bo trung
- `annotations/momo_pilot_dataset.csv`: file de gan nhan thu cong

De tai tao bo du lieu nay, chay:

`./.mlops-venv/bin/python scripts/fetch_momo_reviews.py --count 350 --annotation-count 200`

De auto-label bo du lieu hien tai, chay:

`./.mlops-venv/bin/python scripts/auto_label_momo_dataset.py`

Ket qua se duoc ghi ra:

- `annotations/momo_pilot_autolabeled.csv`
- `reports/momo_auto_label_stats.md`

De tach cac dong can review thu cong, chay:

`./.mlops-venv/bin/python scripts/build_review_queue.py`

Ket qua se duoc ghi ra:

- `annotations/momo_manual_review_queue.csv`
- `reports/momo_manual_review_queue.md`

Trong file queue, ban co the sua cac cot sau:

- `manual_sentiment`
- `manual_user_need`
- `review_decision`
- `reviewer_note`

Gia tri de xuat cho `review_decision`:

- `keep`
- `drop`
- `unsure`

Sau khi review xong, chay:

`./.mlops-venv/bin/python scripts/finalize_momo_dataset.py`

Ket qua se duoc ghi ra:

- `data/processed/momo_dataset_candidate.csv`
- `data/processed/momo_dataset_gold.csv`
- `reports/momo_finalization_report.md`

De train baseline dau tien, chay:

`./.mlops-venv/bin/python scripts/train_baseline_lr.py`

Ket qua se duoc ghi ra:

- `models/baselines/sentiment/model.joblib`
- `models/baselines/user_need/model.joblib`
- `reports/baselines/tfidf_lr_report.md`
- `reports/baselines/sentiment_metrics.json`
- `reports/baselines/user_need_metrics.json`
- `reports/baselines/sentiment_predictions.csv`
- `reports/baselines/user_need_predictions.csv`

De train them baseline LinearSVM, chay:

`./.mlops-venv/bin/python scripts/train_baseline_svm.py`

Ket qua se duoc ghi ra:

- `models/baselines_svm/sentiment/model.joblib`
- `models/baselines_svm/user_need/model.joblib`
- `reports/baselines_svm/tfidf_svm_report.md`
- `reports/baselines_svm/sentiment_metrics.json`
- `reports/baselines_svm/user_need_metrics.json`

De tao bang so sanh baseline, chay:

`./.mlops-venv/bin/python scripts/compare_baselines.py`

Ket qua se duoc ghi ra:

- `reports/baselines/BAO_CAO_SO_SANH_BASELINE.md`

De tao confusion matrix va bang tong hop ket qua cho bao cao, chay:

`./.mlops-venv/bin/python scripts/generate_baseline_figures.py`

Ket qua se duoc ghi ra:

- `reports/figures/baselines/tfidf_lr_sentiment_confusion_matrix.png`
- `reports/figures/baselines/tfidf_lr_user_need_confusion_matrix.png`
- `reports/figures/baselines/tfidf_svm_sentiment_confusion_matrix.png`
- `reports/figures/baselines/tfidf_svm_user_need_confusion_matrix.png`
- `reports/baselines/TONG_HOP_KET_QUA_BASELINE.md`
- `reports/baselines/TONG_HOP_KET_QUA_BASELINE.csv`

Muc tieu hien tai cua do an la tap trung vao:

- bo du lieu va quy trinh gan nhan
- baseline nhe de trien khai
- theo doi thuc nghiem bang MLflow
- monitoring prediction bang Evidently

## Mo rong bo du lieu that

Neu ban muon mo rong du lieu that tu nhieu app Google Play roi train lai model, xem:

- `docs/google_play_corpus_workflow.md`
- `docs/HUONG_DAN_MO_RONG_DU_LIEU_VA_BENCHMARK.md`

Neu `.mlops-venv` chua co `google_play_scraper`, cai them bang:

`./.mlops-venv/bin/pip install google-play-scraper`

## Thu tu nen lam tiep

1. Chon 1 nguon du lieu.
2. Thu thap 200 den 500 comment.
3. Gan nhan theo `docs/annotation_guideline.md`.
4. Tong hop thanh 1 file `csv`.
5. Kiem tra phan bo nhan truoc khi train baseline.
