# Mo rong du lieu that tu Google Play

## Muc tieu

Tai lieu nay mo ta luong mo rong du lieu that de train lai cac model hien co trong repo.

Luot di de xuat:

1. crawl nhieu review that tu nhieu app
2. auto-label va tach review queue
3. finalize thanh candidate/gold
4. train lai nhieu model va so sanh

## 1. Thu thap review that

Script moi:

- `scripts/fetch_google_play_corpus.py`

Vi du lay du lieu tu 3 app:

```bash
./.mlops-venv/bin/python scripts/fetch_google_play_corpus.py \
  --app-id com.mservice.momotransfer=MoMo \
  --app-id com.grabtaxi.passenger=Grab \
  --app-id com.vng.zalopay=ZaloPay \
  --per-app-count 3000 \
  --raw-output data/raw/google_play_reviews_corpus.csv \
  --annotation-output annotations/google_play_reviews_corpus.csv \
  --report reports/google_play_corpus_summary.md
```

Neu ban co san danh sach app trong file CSV:

```csv
com.mservice.momotransfer,MoMo
com.grabtaxi.passenger,Grab
com.vng.zalopay,ZaloPay
com.shopee.vn,Shopee
```

thi chay:

```bash
./.mlops-venv/bin/python scripts/fetch_google_play_corpus.py \
  --app-file docs/google_play_apps.csv \
  --per-app-count 3000
```

## 2. Auto-label va review queue

Co the dung lai script hien co, chi doi duong dan:

Neu `.mlops-venv` chua co `google_play_scraper`, cai them truoc:

```bash
./.mlops-venv/bin/pip install google-play-scraper
```

```bash
./.mlops-venv/bin/python scripts/auto_label_momo_dataset.py \
  --input annotations/google_play_reviews_corpus.csv \
  --output annotations/google_play_reviews_corpus_autolabeled.csv \
  --report reports/google_play_reviews_corpus_autolabel.md
```

```bash
./.mlops-venv/bin/python scripts/build_review_queue.py \
  --input annotations/google_play_reviews_corpus_autolabeled.csv \
  --output annotations/google_play_reviews_corpus_review_queue.csv \
  --summary reports/google_play_reviews_corpus_review_queue.md
```

## 3. Finalize thanh bo train

```bash
./.mlops-venv/bin/python scripts/finalize_momo_dataset.py \
  --auto-input annotations/google_play_reviews_corpus_autolabeled.csv \
  --review-input annotations/google_play_reviews_corpus_review_queue.csv \
  --candidate-output data/processed/google_play_reviews_candidate.csv \
  --gold-output data/processed/google_play_reviews_gold.csv \
  --report reports/google_play_reviews_finalization.md
```

## 4. Train lai va so sanh model

Script moi:

- `scripts/run_model_benchmarks.py`

Vi du chay 3 baseline co dien:

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold.csv \
  --models lr,svm,mlp \
  --experiment-name google_play_gold_v1
```

Neu ban co moi truong PyTorch rieng cho BiLSTM:

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold.csv \
  --models lr,svm,mlp,bilstm \
  --experiment-name google_play_gold_v1 \
  --bilstm-python /duong/dan/toi/python-co-torch
```

Ket qua so sanh se nam o:

- `reports/benchmarks/<experiment-name>/comparison.md`
- `reports/benchmarks/<experiment-name>/comparison.csv`

## Luu y thuc te

- Nen uu tien review that cung domain voi bai toan deploy.
- `macro_f1` quan trong hon `accuracy` neu du lieu lech lop.
- Khong nen xem pseudo-label la tap test chuan.
- Hay giu rieng mot tap `gold` nho nhung duoc review tay ky de danh gia cuoi.
