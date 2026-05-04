# Tong hop ket qua baseline

## Task: `sentiment`

| Model | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | 0.9744 | 0.9692 | 0.9740 | best_macro_f1, removed={"neutral": 1} |
| `TF-IDF + LinearSVM` | 0.9744 | 0.9692 | 0.9740 | removed={"neutral": 1} |

- `TF-IDF + Logistic Regression` confusion matrix: `reports/figures/baselines/tfidf_lr_sentiment_confusion_matrix.png`
- `TF-IDF + LinearSVM` confusion matrix: `reports/figures/baselines/tfidf_svm_sentiment_confusion_matrix.png`

## Task: `user_need`

| Model | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |
|---|---:|---:|---:|---|
| `TF-IDF + Logistic Regression` | 0.8205 | 0.7331 | 0.8137 | best_macro_f1, removed={} |
| `TF-IDF + LinearSVM` | 0.7692 | 0.6585 | 0.7518 | removed={} |

- `TF-IDF + Logistic Regression` confusion matrix: `reports/figures/baselines/tfidf_lr_user_need_confusion_matrix.png`
- `TF-IDF + LinearSVM` confusion matrix: `reports/figures/baselines/tfidf_svm_user_need_confusion_matrix.png`

## Nhan xet de chen bao cao

- `sentiment`: Logistic Regression va LinearSVM dang cho ket qua ngang nhau tren tap MoMo hien tai.
- `user_need`: Logistic Regression dang tot hon SVM theo `macro_f1`.
- Can uu tien `macro_f1` thay vi chi nhin `accuracy` vi bo du lieu dang lech lop.
