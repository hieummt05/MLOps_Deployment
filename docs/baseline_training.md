# Huong dan baseline TF-IDF + Logistic Regression

## Muc tieu

Script `scripts/train_baseline_lr.py` dung de tao baseline dau tien cho 2 bai toan:

- `sentiment`
- `user_need`

No su dung:

- `TF-IDF` de chuyen text thanh vector
- `Logistic Regression` de phan loai

## Vi sao chon baseline nay

- de chay
- de giai thich trong bao cao
- la moc so sanh hop ly truoc khi thu mo hinh sau hon

## Cach chay

```bash
./.codex-venv/bin/python scripts/train_baseline_lr.py
```

## Dau vao

Mac dinh script doc file:

- `data/processed/momo_dataset_gold.csv`

Cot text mac dinh:

- `cleaned_text`

Nhan mac dinh:

- `final_sentiment`
- `final_user_need`

## Dau ra

Script se tao:

- `models/baselines/sentiment/model.joblib`
- `models/baselines/user_need/model.joblib`
- `reports/baselines/tfidf_lr_report.md`
- `reports/baselines/sentiment_metrics.json`
- `reports/baselines/user_need_metrics.json`
- `reports/baselines/sentiment_predictions.csv`
- `reports/baselines/user_need_predictions.csv`

## Giai thich tung phan

### 1. Doc du lieu

Script doc file CSV va giu lai cac dong:

- co `cleaned_text`
- khong bi danh dau `drop`

### 2. Tach theo tung bai toan

Script train 2 model rieng:

- model 1: du doan `final_sentiment`
- model 2: du doan `final_user_need`

Lam nhu vay don gian hon multi-task va rat hop de lam baseline.

### 3. Loc lop qua it mau

Neu 1 nhan co qua it mau, script se tam bo nhan do ra khoi task train.

Ly do:

- tranh loi khi chia `train/test`
- tranh metric qua meo vi lop qua nho

Vi du voi tap hien tai:

- `neutral` cua sentiment moi co 1 mau
- `support_need` cua user_need moi co 2 mau

### 4. Chuyen text thanh vector bang TF-IDF

`TfidfVectorizer` bien moi review thanh 1 vector dac trung dua tren:

- tu don
- cum 2 tu lien nhau

Muc dich:

- giu thong tin tu khoa quan trong
- don gian hon deep learning
- rat hop lam baseline co dien

### 5. Train Logistic Regression

Model Logistic Regression duoc dung vi:

- nhanh
- on dinh
- pho bien trong bai toan phan loai van ban

Script dung `class_weight='balanced'` de giam anh huong lech lop.

### 6. Danh gia

Script chia du lieu thanh `train/test` va bao cao:

- `accuracy`
- `macro_f1`
- `weighted_f1`

`macro_f1` la metric ban nen uu tien nhin trong bai toan lech lop.

### 7. Luu ket qua

Script luu:

- model da train
- file metric JSON
- file du doan tren tap test
- bao cao tong hop Markdown

## Cach doc ket qua

- `accuracy`: tong the doan dung bao nhieu
- `macro_f1`: trung binh F1 giua cac lop, phu hop khi lop lech
- `weighted_f1`: F1 co tinh theo kich thuoc tung lop

Neu `macro_f1` thap hon nhieu so voi `accuracy`, thuong co nghia la model dang hoc tot lop lon nhung hoc kem lop nho.

## Luu y

- Day la baseline dau tien, khong phai ket qua cuoi cung.
- Dataset hien tai con nho, nen metric chi mang tinh tham khao.
- Khi ban review them va tang kich thuoc bo du lieu, nen chay lai script de co ket qua on dinh hon.
