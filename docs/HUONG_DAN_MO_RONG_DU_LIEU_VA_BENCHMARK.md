# Huong dan mo rong du lieu that va benchmark model

## Muc tieu

Tai lieu nay ghi lai phan da bo sung trong repo de:

1. lay them review that tu Google Play
2. dua du lieu moi vao pipeline gan nhan hien co
3. train lai nhieu model tren cung 1 dataset
4. xuat bao cao so sanh de chon model phu hop cho deploy

## Cac file da them

- `scripts/fetch_google_play_corpus.py`
- `scripts/run_model_benchmarks.py`
- `docs/google_play_corpus_workflow.md`

## 1. Lay du lieu that tu Google Play

Script:

- `scripts/fetch_google_play_corpus.py`

Chuc nang:

- nhan nhieu `app_id`
- ho tro doc danh sach app tu file CSV
- phan trang de lay duoc nhieu review hon
- loc review qua ngan
- khu trung lap theo `review_id` va noi dung review
- xuat ra 2 file tuong thich voi pipeline hien tai

File dau ra:

- `data/raw/google_play_reviews_corpus.csv`
- `annotations/google_play_reviews_corpus.csv`
- `reports/google_play_corpus_summary.md`

Vi du:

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

## 2. Noi vao pipeline gan nhan hien co

Sau khi lay review that, co the dung lai cac script cu trong repo:

Neu `.mlops-venv` chua co `google_play_scraper`, cai them truoc:

```bash
./.mlops-venv/bin/pip install google-play-scraper
```

### Auto-label

```bash
./.mlops-venv/bin/python scripts/auto_label_momo_dataset.py \
  --input annotations/google_play_reviews_corpus.csv \
  --output annotations/google_play_reviews_corpus_autolabeled.csv \
  --report reports/google_play_reviews_corpus_autolabel.md
```

### Tao review queue

```bash
./.mlops-venv/bin/python scripts/build_review_queue.py \
  --input annotations/google_play_reviews_corpus_autolabeled.csv \
  --output annotations/google_play_reviews_corpus_review_queue.csv \
  --summary reports/google_play_reviews_corpus_review_queue.md
```

### Finalize thanh dataset train

```bash
./.mlops-venv/bin/python scripts/finalize_momo_dataset.py \
  --auto-input annotations/google_play_reviews_corpus_autolabeled.csv \
  --review-input annotations/google_play_reviews_corpus_review_queue.csv \
  --candidate-output data/processed/google_play_reviews_candidate.csv \
  --gold-output data/processed/google_play_reviews_gold.csv \
  --report reports/google_play_reviews_finalization.md
```

## 3. Train lai va so sanh nhieu model

Script:

- `scripts/run_model_benchmarks.py`

Chuc nang:

- train nhieu model tren cung 1 file input
- ho tro `lr`, `svm`, `mlp`
- co the goi them `bilstm` neu co moi truong Python co `torch`
- ghi log rieng cho tung model
- xuat bao cao Markdown va CSV de so sanh

Dau ra:

- `reports/benchmarks/<experiment-name>/comparison.md`
- `reports/benchmarks/<experiment-name>/comparison.csv`
- `reports/benchmarks/<experiment-name>/<model>/...`
- `models/benchmarks/<experiment-name>/<model>/...`

Vi du:

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold.csv \
  --models lr,svm,mlp \
  --experiment-name google_play_gold_v1
```

Neu co moi truong PyTorch rieng:

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold.csv \
  --models lr,svm,mlp,bilstm \
  --experiment-name google_play_gold_v1 \
  --bilstm-python /duong/dan/toi/python-co-torch
```

## 4. Cach su dung de phuc vu do an

Huong di de xuat:

1. thu thap review that tu nhieu app cung domain
2. auto-label bo lon bang heuristic hoac quy trinh pseudo-label
3. review tay mot phan de tao tap `gold`
4. train nhieu model tren tap `gold`
5. uu tien chon model co `macro_f1` tot va de deploy

## 5. Nhan xet thuc te

- Bo du lieu cu chi khoang `195` dong, chi du lam baseline demo.
- Muon model on hon thi can tang du lieu that truoc khi ky vong accuracy cao.
- `TF-IDF + Logistic Regression` va `TF-IDF + LinearSVM` van la lua chon rat hop ly cho deploy nhe.
- `BiLSTM` chi nen so sanh them khi da co dataset lon hon va moi truong train phu hop.
- `accuracy` khong du, can xem them `macro_f1`, nhat la voi bai toan `user_need`.

## 6. Ghi chu ve buoc tiep theo

Tai lieu nay moi giai quyet:

- lay du lieu that nhieu hon
- noi vao pipeline gan nhan hien co
- train lai va so sanh model

De co dataset lon dung nghia de train tot, van can them mot buoc gan nhan/pseudo-label co chat luong.

## 7. Nhat ky cong viec da lam

Phan nay ghi lai cac buoc da thuc hien truc tiep trong repo `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành`.

### 7.1 Da bo sung script

Da them cac script sau:

- `scripts/fetch_google_play_corpus.py`
- `scripts/run_model_benchmarks.py`
- `scripts/build_claude_review_audit_sample.py`
- `scripts/review_audit_sample.py`
- `scripts/merge_audit_into_review_queue.py`
- `scripts/merge_google_play_corpora.py`
- `scripts/prefill_review_queue_from_existing.py`

### 7.2 Da lay du lieu that tu Google Play

Da chay thu thap review that va tao ra:

- `data/raw/google_play_reviews_corpus.csv`
- `annotations/google_play_reviews_corpus.csv`
- `reports/google_play_corpus_summary.md`

Ket qua thuc te:

- tong so review giu lai: `6000`
- phan bo app:
  - `MoMo`: `3000`
  - `Grab`: `3000`
  - `ZaloPay`: `0`

Nhan xet:

- du lieu da duoc loc trung lap text
- khong co review duoi 3 tu trong file corpus cuoi
- score lech nhieu ve review tieu cuc, nen bai toan `user_need` can review them

### 7.3 Da auto-label va tao review queue

Da chay cac buoc:

- auto-label
- build review queue
- finalize ban dau

File da tao:

- `annotations/google_play_reviews_corpus_autolabeled.csv`
- `annotations/google_play_reviews_corpus_review_queue.csv`
- `data/processed/google_play_reviews_candidate.csv`
- `data/processed/google_play_reviews_gold.csv`
- `reports/google_play_reviews_corpus_autolabel.md`
- `reports/google_play_reviews_corpus_review_queue.md`
- `reports/google_play_reviews_finalization.md`

Ket qua ban dau:

- auto-labeled: `6000` dong
- review queue: `3537` dong
- gold ban dau: `2463` dong

### 7.4 Da dung Claude de review queue

Claude da review file:

- `annotations/google_play_reviews_corpus_review_queue.csv`

Va tao output:

- `annotations/google_play_reviews_corpus_review_queue_claude_reviewed.csv`

Ket qua tong hop tu file Claude-reviewed:

- `keep`: `3488`
- `drop`: `49`
- `unsure`: `0`

### 7.5 Da tao audit sample de review tay

De kiem tra cac nhom de lech nhan, da tao:

- `annotations/google_play_reviews_corpus_review_audit_sample.csv`
- `reports/google_play_reviews_corpus_review_audit_sample.md`

Script su dung:

- `scripts/build_claude_review_audit_sample.py`
- `scripts/review_audit_sample.py`

Ba nhom duoc trich ra de review:

- `service_complaint -> other`
- `bug_report <-> feature_request`
- `positive -> negative`

So dong audit thuc te:

- tong: `104`

Ket qua review tay audit:

- `104/104` dong duoc chap nhan theo nhan Claude

### 7.6 Da merge audit vao queue va finalize lai ban v2

Da tao:

- `annotations/google_play_reviews_corpus_review_queue_v2.csv`
- `data/processed/google_play_reviews_candidate_v2.csv`
- `data/processed/google_play_reviews_gold_v2.csv`
- `reports/google_play_reviews_finalization_v2.md`

Script su dung:

- `scripts/merge_audit_into_review_queue.py`
- `scripts/finalize_momo_dataset.py`

Ket qua `gold_v2`:

- tong so dong: `5951`
- `manual_keep`: `3488`
- `auto_keep`: `2463`
- `drop`: `49`
- `needs_review`: `0`

Phan bo nhan `gold_v2`:

- sentiment:
  - `negative`: `4442`
  - `positive`: `1348`
  - `neutral`: `161`
- user_need:
  - `other`: `2940`
  - `bug_report`: `1506`
  - `service_complaint`: `1328`
  - `feature_request`: `116`
  - `support_need`: `61`

### 7.7 Da benchmark model tren gold_v2

Da chay benchmark tren:

- `data/processed/google_play_reviews_gold_v2.csv`

Bang script:

- `scripts/run_model_benchmarks.py`

Ket qua duoc luu tai:

- `reports/benchmarks/google_play_gold_v2/comparison.md`
- `reports/benchmarks/google_play_gold_v2/comparison.csv`

Hai model da benchmark:

- `TF-IDF + Logistic Regression`
- `TF-IDF + LinearSVM`

Ket qua tot nhat hien tai:

- `sentiment`: `LinearSVM`
  - `accuracy = 0.9050`
  - `macro_f1 = 0.6403`
- `user_need`: `LinearSVM`
  - `accuracy = 0.8655`
  - `macro_f1 = 0.7484`

Nhan xet:

- `gold_v2` kho hon va lon hon `gold_v1`, nen metric thap hon mot chut la binh thuong
- ket qua `v2` dang tin hon de dua vao deploy
- hien tai `LinearSVM` la lua chon hop ly nhat de dua vao luong serving/deployment

### 7.8 File quan trong hien tai

Neu can mo lai nhanh, uu tien cac file sau:

- corpus raw:
  - `data/raw/google_play_reviews_corpus.csv`
- queue Claude-reviewed:
  - `annotations/google_play_reviews_corpus_review_queue_claude_reviewed.csv`
- queue sau merge audit:
  - `annotations/google_play_reviews_corpus_review_queue_v2.csv`
- dataset train cuoi:
  - `data/processed/google_play_reviews_gold_v2.csv`
- bao cao finalization:
  - `reports/google_play_reviews_finalization_v2.md`
- bao cao benchmark:
  - `reports/benchmarks/google_play_gold_v2/comparison.md`

### 7.9 Huong di tiep theo

Huong tiep theo hop ly nhat:

1. chon `LinearSVM` lam model deploy tam thoi
2. xac dinh luong deployment hien dang load model tu dau
3. map model `svm` moi vao duong dan model ma service dang dung
4. neu can, tao them mot tap review tay chuan nho de danh gia cuoi truoc khi demo

## 8. Mo rong them 10k review that

Phan nay ghi lai dot mo rong tiep theo sau khi da co `gold_v2`.

### 8.1 Muc tieu

Muc tieu la lay them khoang `10000` review that de mo rong corpus tu `6000` len `16000`, trong khi van giu lai cac quyet dinh review da co tu bo `v2`.

### 8.2 App da duoc chon

Da test va chon 4 app co the lay review that on dinh:

- `Shopee` - `com.shopee.vn`
- `Lazada` - `com.lazada.android`
- `Gojek` - `com.gojek.app`
- `TikTok` - `com.ss.android.ugc.trill`

### 8.3 Da lay them 10k review that

Da chay:

```bash
./.mlops-venv/bin/python scripts/fetch_google_play_corpus.py \
  --app-id com.shopee.vn=Shopee \
  --app-id com.lazada.android=Lazada \
  --app-id com.gojek.app=Gojek \
  --app-id com.ss.android.ugc.trill=TikTok \
  --per-app-count 2500 \
  --raw-output data/raw/google_play_reviews_extra10k.csv \
  --annotation-output annotations/google_play_reviews_extra10k.csv \
  --report reports/google_play_reviews_extra10k_summary.md
```

Ket qua:

- tong so review moi: `10000`
- phan bo theo app:
  - `Shopee`: `2500`
  - `Lazada`: `2500`
  - `Gojek`: `2500`
  - `TikTok`: `2500`

File tao ra:

- `data/raw/google_play_reviews_extra10k.csv`
- `annotations/google_play_reviews_extra10k.csv`
- `reports/google_play_reviews_extra10k_summary.md`

### 8.4 Da merge voi corpus cu de tao bo 16k

Da chay:

```bash
./.mlops-venv/bin/python scripts/merge_google_play_corpora.py \
  --input annotations/google_play_reviews_corpus.csv \
  --input annotations/google_play_reviews_extra10k.csv \
  --raw-output data/raw/google_play_reviews_corpus_16k.csv \
  --annotation-output annotations/google_play_reviews_corpus_16k.csv \
  --report reports/google_play_reviews_corpus_16k_summary.md
```

Ket qua:

- tong so dong sau merge: `16000`
- so dong trung bi loai: `0`

Phan bo app trong bo `16k`:

- `MoMo`: `3000`
- `Grab`: `3000`
- `Shopee`: `2500`
- `Lazada`: `2500`
- `Gojek`: `2500`
- `TikTok`: `2500`

File tao ra:

- `data/raw/google_play_reviews_corpus_16k.csv`
- `annotations/google_play_reviews_corpus_16k.csv`
- `reports/google_play_reviews_corpus_16k_summary.md`

### 8.5 Da auto-label va tao review queue cho bo 16k

Da chay:

```bash
./.mlops-venv/bin/python scripts/auto_label_momo_dataset.py \
  --input annotations/google_play_reviews_corpus_16k.csv \
  --output annotations/google_play_reviews_corpus_16k_autolabeled.csv \
  --report reports/google_play_reviews_corpus_16k_autolabel.md
```

```bash
./.mlops-venv/bin/python scripts/build_review_queue.py \
  --input annotations/google_play_reviews_corpus_16k_autolabeled.csv \
  --output annotations/google_play_reviews_corpus_16k_review_queue.csv \
  --summary reports/google_play_reviews_corpus_16k_review_queue.md
```

Ket qua:

- auto-labeled: `16000` dong
- review queue: `8767` dong

Thong ke auto-label:

- sentiment:
  - `positive`: `4769`
  - `negative`: `10655`
  - `neutral`: `576`
- user_need:
  - `other`: `12287`
  - `service_complaint`: `1814`
  - `bug_report`: `1318`
  - `feature_request`: `457`
  - `support_need`: `124`

### 8.6 Da prefill quyet dinh review cu vao queue moi

Da chay:

```bash
./.mlops-venv/bin/python scripts/prefill_review_queue_from_existing.py \
  --new-queue annotations/google_play_reviews_corpus_16k_review_queue.csv \
  --existing-reviewed-queue annotations/google_play_reviews_corpus_review_queue_v2.csv \
  --output annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv
```

Ket qua:

- queue moi: `8767` dong
- da prefill tu queue `v2`: `3537` dong
- trong do:
  - `keep`: `3488`
  - `drop`: `49`

File tao ra:

- `annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv`

### 8.7 Da finalize bo mo rong o muc partial

Vi phan review moi chua duoc Claude review tiep, da finalize theo kieu `partial`:

```bash
./.mlops-venv/bin/python scripts/finalize_momo_dataset.py \
  --auto-input annotations/google_play_reviews_corpus_16k_autolabeled.csv \
  --review-input annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv \
  --candidate-output data/processed/google_play_reviews_candidate_v3_partial.csv \
  --gold-output data/processed/google_play_reviews_gold_v3_partial.csv \
  --report reports/google_play_reviews_finalization_v3_partial.md
```

Ket qua:

- tong dau vao: `16000`
- `manual_keep`: `3488`
- `auto_keep`: `7233`
- `drop`: `49`
- `needs_review`: `5230`

File tao ra:

- `data/processed/google_play_reviews_candidate_v3_partial.csv`
- `data/processed/google_play_reviews_gold_v3_partial.csv`
- `reports/google_play_reviews_finalization_v3_partial.md`

Quy mo `gold` tang tu:

- `gold_v2`: `5951`
- `gold_v3_partial`: `10721`

### 8.8 Da benchmark tren gold_v3_partial

Da chay:

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold_v3_partial.csv \
  --models lr,svm \
  --experiment-name google_play_gold_v3_partial
```

Ket qua:

- `reports/benchmarks/google_play_gold_v3_partial/comparison.md`
- `reports/benchmarks/google_play_gold_v3_partial/comparison.csv`

Model tot nhat hien tai van la `LinearSVM`:

- `sentiment`
  - `accuracy = 0.8531`
  - `macro_f1 = 0.6766`
- `user_need`
  - `accuracy = 0.9035`
  - `macro_f1 = 0.8305`

Nhan xet:

- du lieu mo rong lam bai toan kho hon, nhung cung thuc te hon
- `user_need` tren `gold_v3_partial` dang tot hon ro so voi `gold_v2`
- `LinearSVM` van la lua chon hop ly nhat cho deploy nhe

### 8.9 Tinh trang hien tai sau dot +10k

Da hoan thanh:

- lay them `10000` review that
- merge thanh corpus `16000`
- auto-label va tao queue moi
- prefill toan bo quyet dinh review cu
- tao `gold_v3_partial` de train/benchmark tiep

Chua hoan thanh:

- `5230` dong trong queue mo rong van dang `needs_review`
- neu muon co bo `gold_v3` chat luong cao hon, can tiep tuc review phan queue moi

### 8.10 File quan trong cua dot mo rong

- du lieu moi:
  - `data/raw/google_play_reviews_extra10k.csv`
  - `annotations/google_play_reviews_extra10k.csv`
- corpus tong:
  - `data/raw/google_play_reviews_corpus_16k.csv`
  - `annotations/google_play_reviews_corpus_16k.csv`
- queue mo rong:
  - `annotations/google_play_reviews_corpus_16k_review_queue.csv`
  - `annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv`
- dataset train partial:
  - `data/processed/google_play_reviews_gold_v3_partial.csv`
- bao cao:
  - `reports/google_play_reviews_extra10k_summary.md`
  - `reports/google_play_reviews_corpus_16k_summary.md`
  - `reports/google_play_reviews_finalization_v3_partial.md`
  - `reports/benchmarks/google_play_gold_v3_partial/comparison.md`

### 8.11 Chia batch needs_review cho Claude

De giai quyet `5230` dong con `needs_review`, da them:

- `scripts/build_needs_review_batches.py`
- `scripts/merge_reviewed_batches_into_queue.py`
- `scripts/refresh_16k_review_progress.py`
- `docs/PROMPT_CLAUDE_REVIEW_BATCHES_16K.md`

Da chay:

```bash
./.mlops-venv/bin/python scripts/build_needs_review_batches.py
```

Ket qua:

- tong so dong can review: `5230`
- batch size: `200`
- tong so batch: `27`

File tao ra:

- thu muc batch:
  - `annotations/claude_review_batches_16k/`
- manifest:
  - `reports/claude_review_batches_16k_manifest.md`
- prompt cho Claude:
  - `docs/PROMPT_CLAUDE_REVIEW_BATCHES_16K.md`

Huong dan su dung:

1. mo 1 file batch trong `annotations/claude_review_batches_16k/`
2. copy prompt trong `docs/PROMPT_CLAUDE_REVIEW_BATCHES_16K.md`
3. thay `<BATCH_INPUT>` va `<BATCH_OUTPUT>` cho batch tuong ung
4. cho Claude review tung batch
5. sau nay merge cac batch reviewed quay lai queue `16k`

### 8.12 Merge cac batch Claude reviewed quay lai queue 16k

Da them script:

- `scripts/merge_reviewed_batches_into_queue.py`

Chuc nang:

- doc toan bo file CSV trong `annotations/claude_review_batches_16k_reviewed/`
- merge ket qua review quay lai queue `16k`
- cap nhat cac cot:
  - `manual_sentiment`
  - `manual_user_need`
  - `review_decision`
  - `reviewer_note`

Lenh chay:

```bash
./.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py
```

Output mac dinh:

- `annotations/google_play_reviews_corpus_16k_review_queue_merged.csv`

### 8.13 Refresh lai toan bo trang thai sau moi dot review batch

Da them script:

- `scripts/refresh_16k_review_progress.py`

Script nay tu dong chay 3 buoc:

1. merge cac batch reviewed vao queue
2. finalize lai dataset
3. benchmark lai `lr,svm`

Lenh chay:

```bash
./.mlops-venv/bin/python scripts/refresh_16k_review_progress.py
```

Output mac dinh:

- merged queue:
  - `annotations/google_play_reviews_corpus_16k_review_queue_merged.csv`
- candidate:
  - `data/processed/google_play_reviews_candidate_v3_progress.csv`
- gold:
  - `data/processed/google_play_reviews_gold_v3_progress.csv`
- finalization report:
  - `reports/google_play_reviews_finalization_v3_progress.md`
- benchmark report:
  - `reports/benchmarks/google_play_gold_v3_progress/comparison.md`

### 8.14 Trang thai sau khi merge batch_001

Da test voi:

- `annotations/claude_review_batches_16k_reviewed/batch_001.csv`

Ket qua merge:

- tu queue prefilled:
  - `keep`: `3488`
  - `drop`: `49`
  - `needs_review`: `5230`
- sau khi merge `batch_001`:
  - `keep`: `3659`
  - `drop`: `78`
  - `needs_review`: `5030`

Ket qua sau khi refresh:

- finalization report:
  - `reports/google_play_reviews_finalization_v3_progress.md`
- benchmark report:
  - `reports/benchmarks/google_play_gold_v3_progress/comparison.md`

Metric tot nhat hien tai sau `batch_001` van la `LinearSVM`:

- `sentiment`
  - `accuracy = 0.8499`
  - `macro_f1 = 0.6648`
- `user_need`
  - `accuracy = 0.9004`
  - `macro_f1 = 0.8004`

### 8.15 Gom tat ca batch reviewed va theo doi tien do

Da them script:

- `scripts/combine_reviewed_batches.py`

Chuc nang:

- doc toan bo file `batch_*.csv` trong `annotations/claude_review_batches_16k_reviewed/`
- gop cac batch da review thanh 1 file tong
- tao bao cao tien do de biet da xong bao nhieu batch, con bao nhieu batch chua review
- goi y batch tiep theo nen review

Lenh chay:

```bash
./.mlops-venv/bin/python scripts/combine_reviewed_batches.py
```

Output mac dinh:

- file batch da gop:
  - `annotations/claude_review_batches_16k_reviewed_all.csv`
- bao cao tien do:
  - `reports/claude_review_batches_16k_reviewed_progress.md`

Ket qua hien tai:

- tong so batch: `27`
- da review: `1`
- chua review: `26`
- so dong da review: `200`
- so dong chua review: `5030`

Batch da co ket qua:

- `batch_001`
  - `keep`: `171`
  - `drop`: `29`
  - `unsure`: `0`

Goi y buoc tiep theo:

1. review tiep `batch_002` den `batch_006`
2. sau moi 3-5 batch, chay:
   - `./.mlops-venv/bin/python scripts/combine_reviewed_batches.py`
   - `./.mlops-venv/bin/python scripts/refresh_16k_review_progress.py`
3. khi so dong `needs_review` giam manh, benchmark lai de xem metric `user_need` co tiep tuc tang hay khong

### 8.16 Review thu cong toan bo batch bang 1 script

De khong phai mo tung file CSV rieng le, da them script:

- `scripts/review_all_batches.py`

Chuc nang:

- tu dong di qua tat ca file `batch_*.csv` trong `annotations/claude_review_batches_16k/`
- neu batch da co file reviewed trong `annotations/claude_review_batches_16k_reviewed/` thi se resume tu tien do dang do
- luu ngay sau moi dong de co the dung giua chung ma khong mat tien do
- sau khi review xong 1 batch se tu chuyen sang batch tiep theo

Lenh chay co ban:

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py
```

Lenh chay thu nho:

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py --limit 20
```

Lenh bat dau tu 1 batch cu the:

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py --start-batch batch_010
```

Phim tat:

- `a`: chap nhan nhan hien tai trong batch va gan `review_decision=keep`
- `e`: chinh tay `sentiment`, `user_need`, `decision`, `note`
- `d`: drop dong hien tai
- `s`: bo qua dong hien tai, de review sau
- `q`: thoat, co the resume o lan chay sau

Da test nhanh:

- script mo dung dong pending dau tien cua `batch_002`
- thoat bang `q` an toan
- khong ghi de bat thuong len cac batch da review

Quy trinh khuyen nghi:

1. review bang `scripts/review_all_batches.py`
2. sau moi 50-200 dong, chay `scripts/combine_reviewed_batches.py`
3. sau moi 3-5 batch, chay `scripts/refresh_16k_review_progress.py`

### 8.17 Rut gon pham vi review con 1000 dong dang gia nhat

Vi review tay toan bo `5030` dong pending rat ton suc, da them script:

- `scripts/build_priority_review_sample.py`

Muc tieu:

- chon ra `1000` dong pending dang review nhat thay vi om toan bo queue
- uu tien cac lop hiem va de lech nhan:
  - `support_need`
  - `feature_request`
  - `bug_report`
  - `service_complaint`
  - cac dong `other` nhung co dau hieu bug/support/feature/service
- chia san thanh batch de review tiep bang script `review_all_batches.py`

Lenh chay:

```bash
./.mlops-venv/bin/python scripts/build_priority_review_sample.py
```

Output mac dinh:

- file sample:
  - `annotations/google_play_reviews_priority_review_1000.csv`
- batch de review:
  - `annotations/priority_review_1000_batches/`
- bao cao:
  - `reports/google_play_reviews_priority_review_1000.md`

Ket qua hien tai:

- tong so dong chon: `1000`
- so batch: `5`

Phan bo theo app:

- `Gojek`: `231`
- `Lazada`: `308`
- `Shopee`: `271`
- `TikTok`: `190`

Phan bo theo `user_need` heuristic:

- `other`: `582`
- `service_complaint`: `202`
- `bug_report`: `92`
- `feature_request`: `92`
- `support_need`: `32`

Phan bo theo `priority_bucket`:

- `critical_ambiguity`: `718`
- `high_value`: `190`
- `useful`: `92`

Phan bo theo `primary_flag`:

- `needs_manual_review`: `538`
- `long_review`: `462`

Cach review sample 1000 dong:

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py \
  --input-dir annotations/priority_review_1000_batches \
  --output-dir annotations/priority_review_1000_batches_reviewed
```

Sau khi review xong, merge vao queue chinh:

```bash
./.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py \
  --reviewed-dir annotations/priority_review_1000_batches_reviewed \
  --output annotations/google_play_reviews_corpus_16k_review_queue_priority_merged.csv
```

Nhan xet:

- day la huong hop ly hon so voi review toan bo `5030` dong
- phan sample da gom tron cac lop hiem, nen chi can review xong 1000 dong nay la chat luong `user_need` co the tang dang ke
- neu can nhanh hon nua, co the review 2-3 batch dau tien truoc, roi benchmark lai de xem metric da on chua

### 8.18 Dong bo dataset va model deploy vao thu muc deployment

De de trich xuat artifact moi nhat, da them script:

- `scripts/sync_deployment_artifacts.py`

Muc tieu:

- copy bo dataset train dang dung
- copy 2 model deploy hien tai
- copy bao cao benchmark va finalization lien quan
- gom vao 1 cho co dinh: `deployment/current/`
- truoc khi thay `current`, archive ban cu vao `deployment/releases/`

Lenh chay:

```bash
./.mlops-venv/bin/python scripts/sync_deployment_artifacts.py
```

Artifact da duoc dong bo hien tai:

- dataset:
  - `deployment/current/datasets/google_play_reviews_gold_v3_progress.csv`
- sentiment model:
  - `deployment/current/models/sentiment/model.joblib`
- user_need model:
  - `deployment/current/models/user_need/model.joblib`
- reports:
  - `deployment/current/reports/comparison.md`
  - `deployment/current/reports/google_play_reviews_finalization_v3_progress.md`
- manifest:
  - `deployment/current/DEPLOYMENT_ARTIFACTS.md`

Release da duoc tao:

- `deployment/releases/google_play_reviews_gold_v3_progress__20260328_083057/`
- `deployment/releases/README.md`

Lua chon model deploy hien tai:

- `sentiment`: `TF-IDF + Logistic Regression`
- `user_need`: `TF-IDF + LinearSVM`

Nguon goc artifact:

- dataset nguon:
  - `data/processed/google_play_reviews_gold_v3_progress.csv`
- sentiment model nguon:
  - `models/benchmarks/google_play_gold_v3_progress/lr/sentiment/model.joblib`
- user_need model nguon:
  - `models/benchmarks/google_play_gold_v3_progress/svm/user_need/model.joblib`

### 8.19 Tao release index tong hop

De khong phai mo tung thu muc release rieng le, da them script:

- `scripts/build_release_index.py`

Muc tieu:

- quet toan bo `deployment/releases/*/DEPLOYMENT_ARTIFACTS.md`
- doc thong tin dataset, model, benchmark, finalization cua tung release
- them ca thong tin tu `deployment/current/DEPLOYMENT_ARTIFACTS.md`
- xuat 1 file tong hop de xem nhanh toan bo lich su artifact

Lenh chay:

```bash
./.mlops-venv/bin/python scripts/build_release_index.py
```

Output:

- `deployment/releases/INDEX.md`

Trang thai hien tai:

- current deployment da duoc dua vao index
- so release archive hien tai: `1`

File index nay cho phep nhin nhanh:

- ban `current` dang dung dataset nao
- sentiment model va user_need model nao dang duoc chon
- moi release cu da duoc luu voi benchmark/finalization nao

### 8.20 Da tach file quy tac rieng ra ngoai thu muc do an

De giu cho bao cao nay chi con vai tro tong hop cong viec da lam, da tao file quy tac rieng tai:

- `docs/QUY_TAC_LAM_VIEC_DO_AN.md`

File nay ghi cac quy dinh ve:

- cach phan tach bao cao / luu y / quy tac
- cach cap nhat `deployment/current/`
- cach archive ban cu vao `deployment/releases/`
- cach cap nhat `deployment/releases/INDEX.md`

### 8.21 Da merge 1000 dong review uu tien va benchmark lai

Sau khi review tay xong toan bo `1000` dong trong sample uu tien, da chay:

```bash
./.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py \
  --base-queue annotations/google_play_reviews_corpus_16k_review_queue_merged.csv \
  --reviewed-dir annotations/priority_review_1000_batches_reviewed \
  --output annotations/google_play_reviews_corpus_16k_review_queue_v4_priority1000.csv
```

```bash
./.mlops-venv/bin/python scripts/finalize_momo_dataset.py \
  --auto-input annotations/google_play_reviews_corpus_16k_autolabeled.csv \
  --review-input annotations/google_play_reviews_corpus_16k_review_queue_v4_priority1000.csv \
  --candidate-output data/processed/google_play_reviews_candidate_v4_priority1000.csv \
  --gold-output data/processed/google_play_reviews_gold_v4_priority1000.csv \
  --report reports/google_play_reviews_finalization_v4_priority1000.md
```

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold_v4_priority1000.csv \
  --models lr,svm \
  --experiment-name google_play_gold_v4_priority1000
```

File tao ra:

- queue moi:
  - `annotations/google_play_reviews_corpus_16k_review_queue_v4_priority1000.csv`
- candidate:
  - `data/processed/google_play_reviews_candidate_v4_priority1000.csv`
- gold:
  - `data/processed/google_play_reviews_gold_v4_priority1000.csv`
- finalization report:
  - `reports/google_play_reviews_finalization_v4_priority1000.md`
- benchmark report:
  - `reports/benchmarks/google_play_gold_v4_priority1000/comparison.md`

Ket qua finalization:

- tong dau vao: `16000`
- `drop`: `78`
- `manual_keep`: `4659`
- `auto_keep`: `7233`
- `needs_review`: `4030`

Quy mo gold:

- `gold_v3_progress`: `10892`
- `gold_v4_priority1000`: `11892`

Ket qua benchmark moi nhat:

- `sentiment`
  - `TF-IDF + Logistic Regression`: `accuracy = 0.8200`, `macro_f1 = 0.6450`
  - `TF-IDF + LinearSVM`: `accuracy = 0.8474`, `macro_f1 = 0.6508`
- `user_need`
  - `TF-IDF + Logistic Regression`: `accuracy = 0.8478`, `macro_f1 = 0.7826`
  - `TF-IDF + LinearSVM`: `accuracy = 0.8705`, `macro_f1 = 0.8195`

So sanh voi moc truoc `gold_v3_progress`:

- `user_need` da tang:
  - `LinearSVM macro_f1`: `0.8004 -> 0.8195`
- `sentiment` giam nhe:
  - `LR macro_f1`: `0.6674 -> 0.6450`
  - `SVM macro_f1`: `0.6648 -> 0.6508`

Nhan xet:

- 1000 dong review uu tien da giup bai toan `user_need` ro hon
- phan `sentiment` hien chua tang, kha nang cao do bo du lieu sau review kho hon va lech nhieu ve comment tieu cuc
- hien tai co the uu tien 2 huong:
  - neu can tang chat luong `user_need`, moc `v4_priority1000` co gia tri ro rang
  - neu can giu `sentiment` on hon, can review them nhom dong de lech cam xuc truoc khi thay artifact deploy

### 8.22 Tao sample 500 dong de go sentiment

De xu ly tiep bai toan `sentiment`, da them script:

- `scripts/build_sentiment_review_sample.py`

Muc tieu:

- trich rieng mot sample nho tu phan queue con lai
- tap trung vao cac case de lech cam xuc:
  - `score_text_mismatch`
  - review co ca tu khoa tich cuc va tieu cuc
  - comment ngan mo ho
  - cac dong `positive` va `neutral` con pending

Da chay:

```bash
./.mlops-venv/bin/python scripts/build_sentiment_review_sample.py
```

File tao ra:

- sample tong:
  - `annotations/google_play_reviews_sentiment_review_500.csv`
- batch de review:
  - `annotations/sentiment_review_500_batches/`
- bao cao:
  - `reports/google_play_reviews_sentiment_review_500.md`

Ket qua:

- tong so dong duoc chon: `500`
- tong so batch: `5`

Phan bo theo app:

- `Gojek`: `134`
- `Lazada`: `133`
- `Shopee`: `125`
- `TikTok`: `108`

Phan bo theo sentiment heuristic:

- `negative`: `401`
- `positive`: `85`
- `neutral`: `14`

Phan bo theo priority bucket:

- `critical_sentiment`: `372`
- `high_value_sentiment`: `75`
- `useful_sentiment`: `53`

Ly do chon pho bien:

- `mixed_polarity_cues`: `350`
- `negative_with_positive_cue`: `342`
- `score_text_mismatch`: `35`
- `very_short_text`: `49`
- `mild_short_phrase`: `47`

Lenh review:

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py \
  --input-dir annotations/sentiment_review_500_batches \
  --output-dir annotations/sentiment_review_500_batches_reviewed
```

Huong tiep theo:

1. review xong `500` dong nay
2. merge vao queue `v4_priority1000`
3. finalize thanh `gold_v5`
4. benchmark lai de xem `sentiment` co phuc hoi tot hon hay khong

### 8.23 Da merge 500 dong sentiment review va benchmark lai

Sau khi review tay xong toan bo `500` dong trong sample sentiment, da chay:

```bash
./.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py \
  --base-queue annotations/google_play_reviews_corpus_16k_review_queue_v4_priority1000.csv \
  --reviewed-dir annotations/sentiment_review_500_batches_reviewed \
  --output annotations/google_play_reviews_corpus_16k_review_queue_v5_sentiment500.csv
```

```bash
./.mlops-venv/bin/python scripts/finalize_momo_dataset.py \
  --auto-input annotations/google_play_reviews_corpus_16k_autolabeled.csv \
  --review-input annotations/google_play_reviews_corpus_16k_review_queue_v5_sentiment500.csv \
  --candidate-output data/processed/google_play_reviews_candidate_v5_sentiment500.csv \
  --gold-output data/processed/google_play_reviews_gold_v5_sentiment500.csv \
  --report reports/google_play_reviews_finalization_v5_sentiment500.md
```

```bash
./.mlops-venv/bin/python scripts/run_model_benchmarks.py \
  --input data/processed/google_play_reviews_gold_v5_sentiment500.csv \
  --models lr,svm \
  --experiment-name google_play_gold_v5_sentiment500
```

File tao ra:

- queue moi:
  - `annotations/google_play_reviews_corpus_16k_review_queue_v5_sentiment500.csv`
- candidate:
  - `data/processed/google_play_reviews_candidate_v5_sentiment500.csv`
- gold:
  - `data/processed/google_play_reviews_gold_v5_sentiment500.csv`
- finalization report:
  - `reports/google_play_reviews_finalization_v5_sentiment500.md`
- benchmark report:
  - `reports/benchmarks/google_play_gold_v5_sentiment500/comparison.md`

Ket qua finalization:

- tong dau vao: `16000`
- `drop`: `78`
- `manual_keep`: `5159`
- `auto_keep`: `7233`
- `needs_review`: `3530`

Quy mo gold:

- `gold_v4_priority1000`: `11892`
- `gold_v5_sentiment500`: `12392`

Ket qua benchmark moi nhat:

- `sentiment`
  - `TF-IDF + Logistic Regression`: `accuracy = 0.8119`, `macro_f1 = 0.6518`
  - `TF-IDF + LinearSVM`: `accuracy = 0.8374`, `macro_f1 = 0.6317`
- `user_need`
  - `TF-IDF + Logistic Regression`: `accuracy = 0.8374`, `macro_f1 = 0.7780`
  - `TF-IDF + LinearSVM`: `accuracy = 0.8688`, `macro_f1 = 0.8229`

So sanh voi moc `v4_priority1000`:

- `sentiment`
  - `LR macro_f1`: `0.6450 -> 0.6518`
  - `SVM macro_f1`: `0.6508 -> 0.6317`
- `user_need`
  - `SVM macro_f1`: `0.8195 -> 0.8229`

So sanh voi moc `v3_progress` dang duoc dung de doi chieu:

- `sentiment` tot nhat van la:
  - `LR macro_f1 = 0.6674` o `v3_progress`
- `user_need` tot nhat hien tai la:
  - `LinearSVM macro_f1 = 0.8229` o `v5_sentiment500`

Nhan xet:

- sample `500` dong sentiment da giup `sentiment` hoi lai so voi `v4_priority1000`
- tuy nhien `sentiment` van chua vuot moc `v3_progress`
- `user_need` tiep tuc tang va hien dang la moc tot nhat
- vi vay, o thoi diem nay chua nen promote toan bo `deployment/current` neu muon giu `sentiment` o muc tot nhat

### 8.24 Promote ban deploy hybrid vao deployment/current

Sau khi doi chieu cac metric, da chon cach deploy hybrid:

- `sentiment`: giu model tot nhat tu `v3_progress`
- `user_need`: nang cap len model tot nhat tu `v5_sentiment500`

Da tao bao cao lua chon:

- `reports/deployment_hybrid_selection_2026-03-29.md`

Da chay:

```bash
./.mlops-venv/bin/python scripts/sync_deployment_artifacts.py \
  --dataset data/processed/google_play_reviews_gold_v5_sentiment500.csv \
  --sentiment-model models/benchmarks/google_play_gold_v3_progress/lr/sentiment/model.joblib \
  --user-need-model models/benchmarks/google_play_gold_v5_sentiment500/svm/user_need/model.joblib \
  --benchmark-report reports/deployment_hybrid_selection_2026-03-29.md \
  --finalization-report reports/google_play_reviews_finalization_v5_sentiment500.md \
  --sentiment-model-label "TF-IDF + Logistic Regression (v3_progress)" \
  --user-need-model-label "TF-IDF + LinearSVM (v5_sentiment500)"
```

```bash
./.mlops-venv/bin/python scripts/build_release_index.py
```

Ket qua:

- `deployment/current/` da duoc cap nhat thanh ban hybrid moi
- `deployment/releases/` da archive ban current cu truoc khi thay the
- `deployment/releases/INDEX.md` da duoc refresh

Artifact current hien tai:

- dataset:
  - `deployment/current/datasets/google_play_reviews_gold_v5_sentiment500.csv`
- sentiment model:
  - `deployment/current/models/sentiment/model.joblib`
  - nguon: `models/benchmarks/google_play_gold_v3_progress/lr/sentiment/model.joblib`
- user_need model:
  - `deployment/current/models/user_need/model.joblib`
  - nguon: `models/benchmarks/google_play_gold_v5_sentiment500/svm/user_need/model.joblib`
- report chon deploy:
  - `deployment/current/reports/deployment_hybrid_selection_2026-03-29.md`

Nhan xet:

- day la moc deploy hop ly nhat hien tai neu uu tien chot som
- `sentiment` van giu duoc model tot nhat
- `user_need` da duoc nang cap len model co ket qua tot nhat moi nhat

### 8.25 Bo sung MLflow + Evidently vao bao cao tuan 3

Da bo sung phan cai dat va minh hoa `MLflow` + `Evidently` vao bao cao tuan 3.

Luu y cach trinh bay:

- phan artifact deploy that trong repo van giu moc `hybrid` moi nhat
- rieng bao cao tuan 3 su dung moc `6k` de chup giao dien va minh hoa phan logging/monitoring
- cach nay giup noi dung tuan 3 dong nhat hon voi tien do demo ban dau

Da them script:

- `scripts/log_current_deployment_to_mlflow.py`
- `scripts/push_current_deployment_to_evidently.py`
- `scripts/log_week3_demo_to_mlflow.py`
- `scripts/push_week3_demo_to_evidently.py`

Da chay cho phan bao cao tuan 3:

```bash
./.mlops-venv/bin/python scripts/log_week3_demo_to_mlflow.py
./.mlops-venv/bin/python scripts/push_week3_demo_to_evidently.py
./.mlops-venv/bin/python scripts/rewrite_week3_template_report.py
```

Ket qua:

- da tao experiment `momo-week3-demo-6k` trong `mlflow.db`
- da log 2 run minh hoa:
  - `sentiment`: `tfidf_lr` tai `google_play_gold_v2`
  - `user_need`: `tfidf_svm` tai `google_play_gold_v2`
- da push prediction output vao `evidently_workspace` cho 2 project:
  - `week3-demo-sentiment`
  - `week3-demo-user_need`

Da cap nhat file bao cao:

- `reports/weekly/tuan_3/Content (2).docx`

Da tao them hinh minh hoa bang tieng Anh:

- `reports/weekly/tuan_3/week3_mlflow_evidently_setup_en.png`
- `reports/weekly/tuan_3/week3_current_model_metrics_en.png`

Thong so duoc dua vao bao cao:

- `sentiment` demo 6k:
  - `TF-IDF + Logistic Regression`
  - checkpoint `google_play_gold_v2`
  - `accuracy = 0.8773`
  - `macro_f1 = 0.6431`
- `user_need` demo 6k:
  - `TF-IDF + LinearSVM`
  - checkpoint `google_play_gold_v2`
  - `accuracy = 0.8655`
  - `macro_f1 = 0.7484`

Cap nhat sau khi doi chieu lai bao cao tuan 3 theo nhan xet cua Claude:

- da sua lai `reports/weekly/tuan_3/Content (2).docx` theo moc du lieu moi nhat:
  - `16000` dong raw
  - `12392` dong gold
- da bo sung ro:
  - bang so sanh `LR vs SVM` cho ca `sentiment` va `user_need`
  - mo ta quy trinh gan nhan ban tu dong + review thu cong
  - phan giai thich class imbalance
  - lien he giua training/tracking va pipeline `MLOps/GitOps/Kubernetes`
- da dong bo file tom tat:
  - `reports/weekly/tuan_3/BAO_CAO_TUAN_3_TOM_TAT.md`
- luu y:
  - anh `MLflow/Evidently` trong bao cao duoc giu nhu phan minh hoa cho tracking/monitoring
  - bang benchmark chinh trong bao cao su dung so lieu moi nhat tu checkpoint `gold_v5`

Cap nhat them cho phan screenshot bao cao tuan 3:

- da chon va chen lai cac screenshot moi trong `reports/weekly/tuan_3/Content (2).docx`
- bo hinh duoc su dung trong muc `3.4`:
  - `MLflow sentiment`: `Screenshot 2026-03-31 001636.png`
  - `MLflow user_need`: `Screenshot 2026-03-31 001623.png`
  - `Evidently sentiment`: `Screenshot 2026-03-31 001759.png`
  - `Evidently user_need`: `Screenshot 2026-03-31 001743.png`
- da sua lai phan dien giai theo tung hinh:
  - `Hinh 3`: run sentiment tot nhat toan repository (`v3_progress`)
  - `Hinh 4`: run user_need tot nhat hien tai (`v5_sentiment500`)
  - `Hinh 5-6`: quality metrics + confusion matrix tren Evidently

### 8.26 Kiem tra artifact deploy hien tai va thu deploy tay

Da kiem tra thu muc `deployment/current/`:

- dataset: `deployment/current/datasets/google_play_reviews_gold_v5_sentiment500.csv`
- sentiment model: `deployment/current/models/sentiment/model.joblib`
- user_need model: `deployment/current/models/user_need/model.joblib`

Ket qua smoke test:

- ca 2 model deu `load` thanh cong bang `joblib`
- `sentiment` la `TfidfVectorizer + LogisticRegression`
- `user_need` la `TfidfVectorizer + LinearSVC`
- do tre suy luan trung binh tren CPU cuc nhe:
  - `sentiment`: mean ~ `0.408 ms/request`
  - `user_need`: mean ~ `0.417 ms/request`

Luu y quan trong:

- model duoc train tren cot `cleaned_text`
- neu deploy tay ma dua thang `raw_text` khong qua lam sach thi ket qua co the lech dang ke
- khi thu voi cau tieng Viet co dau va duoc lam sach nhe, ket qua du doan hop ly hon ro ret

Da them wrapper deploy tay toi thieu:

- `scripts/current_deployment_api.py`

Script nay:

- nap model tu `deployment/current/models/...`
- tu lam sach `raw_text` theo cung quy tac nhu buoc thu thap corpus
- mo endpoint:
  - `GET /health`
  - `POST /predict`

Da test local thanh cong voi:

```bash
./.mlops-venv/bin/python scripts/current_deployment_api.py --host 127.0.0.1 --port 8010
curl -s http://127.0.0.1:8010/health
curl -s -X POST http://127.0.0.1:8010/predict -H 'Content-Type: application/json' -d '{"text":"Ứng dụng bị lỗi, đăng nhập không được, cứ bị văng ra"}'
```

Ket qua mau:

- `sentiment = negative`
- `user_need = bug_report`
