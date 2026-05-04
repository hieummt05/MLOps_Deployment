# So sanh baseline co dien

## Task: `sentiment`

| Model | Accuracy | Macro-F1 | Weighted-F1 | Notes |
|---|---:|---:|---:|---|
| `tfidf_lr` | 0.9744 | 0.9692 | 0.9740 | best_macro_f1, removed={'neutral': 1} |
| `tfidf_svm` | 0.9744 | 0.9692 | 0.9740 | removed={'neutral': 1} |

## Task: `user_need`

| Model | Accuracy | Macro-F1 | Weighted-F1 | Notes |
|---|---:|---:|---:|---|
| `tfidf_lr` | 0.8205 | 0.7331 | 0.8137 | best_macro_f1 |
| `tfidf_svm` | 0.7692 | 0.6585 | 0.7518 |  |

## Nhan xet nhanh

- Uu tien so sanh theo `macro_f1` khi du lieu lech lop.
- `accuracy` cao nhung `macro_f1` thap thuong cho thay model hoc tot lop lon hon lop nho.
- Khi dataset tang kich thuoc hoac duoc review ky hon, nen chay lai ca hai baseline de cap nhat bang so sanh.
