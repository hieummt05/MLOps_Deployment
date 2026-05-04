# Huong dan chup man hinh MLflow + Evidently cho bao cao tuan 3

Muc tieu:

- chi chup phan minh hoa cho moc du lieu `6k`
- dung checkpoint `google_play_gold_v2`
- dung de chen vao bao cao tuan 3

## 1. Mo giao dien

Chay 2 lenh sau o repo:

```bash
./scripts/start_mlflow_ui.sh
./scripts/start_evidently_ui.sh
```

Neu muon chay thu cong, can bo sung `PATH` cua `.mlops-venv/bin` truoc:

```bash
PATH="$PWD/.mlops-venv/bin:$PATH" ./.mlops-venv/bin/python -m mlflow server --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000
PATH="$PWD/.mlops-venv/bin:$PATH" ./.mlops-venv/bin/evidently ui --workspace evidently_workspace --host 127.0.0.1 --port 8000
```

Mo trinh duyet:

- MLflow: `http://127.0.0.1:5000`
- Evidently: `http://127.0.0.1:8000`

## 2. Anh nen chup trong MLflow

### Anh 1: danh sach experiment

Can thay:

- experiment `momo-week3-demo-6k`

Goi y:

- chup toan bo trang danh sach experiment
- neu duoc, can khung co ten experiment va so run

### Anh 2: run sentiment

Mo run:

- `week3_demo_sentiment_tfidf_lr_google_play_gold_v2`

Can thay:

- `accuracy = 0.8773`
- `macro_f1 = 0.6431`
- `weighted_f1 = 0.8863`
- `task = sentiment`
- `checkpoint = google_play_gold_v2`

Nen chup:

- phan `Metrics`
- phan `Params`
- ten run o tren cung

### Anh 3: run user_need

Mo run:

- `week3_demo_user_need_tfidf_svm_google_play_gold_v2`

Can thay:

- `accuracy = 0.8655`
- `macro_f1 = 0.7484`
- `weighted_f1 = 0.8645`
- `task = user_need`
- `checkpoint = google_play_gold_v2`

Nen chup:

- phan `Metrics`
- phan `Params`
- ten run o tren cung

## 3. Anh nen chup trong Evidently

### Anh 4: danh sach project

Can thay:

- `week3-demo-sentiment`
- `week3-demo-user_need`

Nen chup:

- trang danh sach project
- co the hien ca 2 project trong cung 1 anh

### Anh 5: project sentiment

Mo project:

- `week3-demo-sentiment`

Nen chup:

- trang tong quan hoac report dau tien
- phan thong tin classification report / prediction quality neu giao dien hien
- ten project o tren cung

### Anh 6: project user_need

Mo project:

- `week3-demo-user_need`

Nen chup:

- trang tong quan hoac report dau tien
- ten project o tren cung
- neu co bang thong ke classification thi de hien ra trong khung chup

## 4. Cach chen vao bao cao

Neu muon gon:

- chen `2` anh MLflow
- chen `1` anh Evidently

Neu muon day du hon:

- chen `3` anh MLflow
- chen `2` anh Evidently

## 5. Ghi chu de viet bao cao

Ban co the mo ta ngan gon nhu sau:

- `MLflow` duoc su dung de theo doi qua trinh huan luyen, luu tham so va cac metric danh gia cua mo hinh.
- `Evidently` duoc su dung de quan sat ket qua prediction output va ho tro minh hoa phan monitoring cho mo hinh trong luc train.
- O tuan 3, nhom su dung checkpoint `google_play_gold_v2` de minh hoa giao dien cua 2 cong cu nay.
