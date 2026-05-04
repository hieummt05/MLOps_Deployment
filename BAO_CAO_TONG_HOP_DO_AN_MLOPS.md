# Bao cao tong hop tien do du an

- Ngay cap nhat: `2026-03-19`
- Thu muc chinh: `/home/administrator/HK2_2025-2026/Do an chuyen nganh`
- Pham vi hien tai:
  - Phan loai cam xuc binh luan tieng Viet (`sentiment`)
  - Phat hien nhu cau nguoi dung tu binh luan (`user_need`)
  - Nguon du lieu pilot: review Google Play cua ung dung `MoMo`

## 1. Muc tieu da thuc hien

Du an da hoan thanh duoc mot vong pilot tu dau den cuoi, gom:

1. Thu thap du lieu review thuc te tu Google Play.
2. Tao bo du lieu pilot de gan nhan.
3. Auto-label bo du lieu de tang toc do xu ly ban dau.
4. Tao hang doi review thu cong cho cac truong hop kho.
5. Review tay va finalization de tao tap `gold`.
6. Train va danh gia baseline co dien.
7. Tao bao cao tong hop va confusion matrix phuc vu viet bao cao mon hoc.

## 2. Nhung gi da lam duoc

### 2.1. Thu thap va to chuc du lieu

- Da chon nguon du lieu pilot la review Google Play cua app `MoMo`.
- Da thu thap va loc duoc `194` review hop le.
- Da luu du lieu vao cac tep:
  - `data/raw/momo_google_play_reviews.csv`
  - `annotations/momo_pilot_dataset.csv`
  - `annotations/momo_pilot_autolabeled.csv`

### 2.2. Auto-label va tach queue review tay

- Da auto-label cho 2 bai toan:
  - `sentiment`
  - `user_need`
- Da tao hang doi review thu cong gom `99` dong co dau hieu:
  - `possible_spam`
  - `mixed_signal`
  - `needs_manual_review`
  - `long_review`
- Da tao cac tep tong hop:
  - `reports/momo_auto_label_stats.md`
  - `reports/momo_manual_review_queue.md`

### 2.3. Review tay va finalization

- Da review xong `99/99` dong trong `annotations/momo_manual_review_queue.csv`.
- Ket qua finalization hien tai:
  - Tong so dong dau vao: `194`
  - `manual_keep`: `99`
  - `auto_keep`: `95`
  - `drop`: `0`
  - `needs_review`: `0`
  - `unsure`: `0`
- Da tao lai tep:
  - `data/processed/momo_dataset_candidate.csv`
  - `data/processed/momo_dataset_gold.csv`
  - `reports/momo_finalization_report.md`

### 2.4. Sua logic tao tap gold

Trong qua trinh kiem tra sau review, phat hien script finalization cu chi dua vao `gold` cac dong co `review_flags == ""`, dan den `manual_keep` khong duoc dua vao tap huan luyen.

Da sua script:

- `scripts/finalize_momo_dataset.py`

Sau khi sua, tap `gold` da duoc cap nhat dung tu `95` dong len `194` dong.

### 2.5. Tao script ho tro review queue

Da tao script:

- `scripts/review_momo_queue.py`

Muc dich:

- Duyet tung dong can review trong terminal
- Chon `keep/drop/unsure`
- Cho phep override nhan neu can
- Tu dong luu sau moi dong
- Co the goi lai `finalize` sau khi review

## 3. Hien trang bo du lieu gold

- Tong so mau: `194`

### 3.1. Phan bo sentiment

| Label | So luong |
|---|---:|
| `negative` | 136 |
| `positive` | 57 |
| `neutral` | 1 |

### 3.2. Phan bo user_need

| Label | So luong |
|---|---:|
| `other` | 125 |
| `bug_report` | 30 |
| `service_complaint` | 29 |
| `feature_request` | 8 |
| `support_need` | 2 |

Nhan xet nhanh:

- Du lieu `sentiment` lech ve nhom `negative`.
- Du lieu `user_need` lech rat manh ve nhom `other`.
- Lop `support_need` qua it mau, co the gay bat on khi train va danh gia.

## 4. Ket qua mo hinh moi nhat tren tap gold 194 dong

### 4.1. Baseline duoc rerun sau khi hoan thanh review tay

| Task | Model | Accuracy | Macro-F1 | Weighted-F1 |
|---|---|---:|---:|---:|
| `sentiment` | `TF-IDF + Logistic Regression` | 0.9744 | 0.9692 | 0.9740 |
| `sentiment` | `TF-IDF + LinearSVM` | 0.9744 | 0.9692 | 0.9740 |
| `user_need` | `TF-IDF + Logistic Regression` | 0.8205 | 0.7331 | 0.8137 |
| `user_need` | `TF-IDF + LinearSVM` | 0.7692 | 0.6585 | 0.7518 |

Bao cao chi tiet:

- `reports/baselines/tfidf_lr_report.md`
- `reports/baselines_svm/tfidf_svm_report.md`
- `reports/baselines/BAO_CAO_SO_SANH_BASELINE.md`
- `reports/baselines/TONG_HOP_KET_QUA_BASELINE.md`

Hinh anh confusion matrix:

- `reports/figures/baselines/tfidf_lr_sentiment_confusion_matrix.png`
- `reports/figures/baselines/tfidf_lr_user_need_confusion_matrix.png`
- `reports/figures/baselines/tfidf_svm_sentiment_confusion_matrix.png`
- `reports/figures/baselines/tfidf_svm_user_need_confusion_matrix.png`

### 4.2. Nhan xet ket qua baseline moi nhat

- Bai toan `sentiment` dang cho ket qua rat tot.
- Logistic Regression va LinearSVM dang cho ket qua ngang nhau tren `sentiment`.
- Bai toan `user_need` kho hon ro ret do lech lop va du lieu it.
- Tren `user_need`, Logistic Regression dang tot hon LinearSVM theo `macro_f1`.

## 5. Ket qua thu nghiem truoc do

Du an da tung chay them:

- `TF-IDF + MLP`
- `BiLSTM`

Luu y:

- Cac ket qua nay duoc train tren tap `gold` cu chi co `95` dong.
- Vi vay khong nen so sanh truc tiep voi baseline moi nhat sau khi bo du lieu da tang len `194` dong.

Ket qua tham khao:

| Task | Model | Accuracy | Macro-F1 | Ghi chu |
|---|---|---:|---:|---|
| `sentiment` | `TF-IDF + MLP` | 0.8947 | 0.8944 | tap cu 95 dong |
| `user_need` | `TF-IDF + MLP` | 0.5789 | 0.3278 | tap cu 95 dong |
| `sentiment` | `BiLSTM` | 0.8421 | 0.8421 | tap cu 95 dong |
| `user_need` | `BiLSTM` | 0.5263 | 0.2545 | tap cu 95 dong |

Bao cao tham khao:

- `reports/baselines_mlp/tfidf_mlp_report.md`
- `reports/bilstm/bilstm_report.md`

## 6. Danh gia tong the

Den thoi diem hien tai, du an da hoan thanh mot pipeline kha day du:

- Co du lieu raw
- Co bo du lieu pilot
- Co queue review thu cong
- Co tap `gold` da chot
- Co baseline da rerun tren bo du lieu da review
- Co bao cao ket qua va hinh anh phuc vu viet bao cao

Day la mot moc tot de:

- viet phan thuc nghiem trong bao cao
- trich bang ket qua baseline
- giai thich quy trinh xay dung du lieu
- so sanh giua cac mo hinh co dien

## 7. De xuat buoc tiep theo

### 7.1. Uu tien ngan han

1. Chon `TF-IDF + Logistic Regression` lam baseline chinh cho bai toan `user_need`.
2. Chon `TF-IDF + Logistic Regression` hoac `LinearSVM` cho `sentiment` vi hai mo hinh dang ngang nhau.
3. Trich cac bang ket qua va confusion matrix vao bao cao mon hoc.

### 7.2. Neu con thoi gian

1. Thu them du lieu cho cac lop hiem:
   - `support_need`
   - `feature_request`
2. Rerun lai:
   - `scripts/train_baseline_mlp.py`
   - `scripts/train_bilstm.py`
   tren tap `gold` moi `194` dong de co so sanh cong bang hon.
3. Neu can lam dep quy trinh MLOps, co the tiep tuc voi:
   - `scripts/log_experiments_to_mlflow.py`
   - `scripts/push_predictions_to_evidently.py`

## 8. Ket luan ngan

Du an da vuot qua giai doan chuan bi du lieu va da co du ket qua thuc nghiem ban dau tren bo du lieu da review tay. O thoi diem hien tai, baseline manh nhat va on dinh nhat la:

- `sentiment`: Logistic Regression va LinearSVM dang ngang nhau
- `user_need`: Logistic Regression dang tot nhat

Nui that lon nhat con lai khong nam o script hay pipeline, ma nam o kich thuoc va su can bang nhan cua bo du lieu, dac biet la cac lop `support_need` va `feature_request`.
