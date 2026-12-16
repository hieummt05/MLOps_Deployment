# Training Management — nạp dữ liệu đã duyệt

## Thao tác và kiểm tra

1. Đăng nhập qua mạng nội bộ bằng admin hoặc AI engineer. Chọn workspace ở Training Management, sau đó chọn Basic, Pro hoặc VIP **trước khi** chọn Upload labeled CSV. Thay workspace/tier yêu cầu kiểm tra lại file.
2. Download CSV template là tệp chỉ có header `text,emotion`. Lưu UTF-8 (có thể có BOM), 1–250 dòng dữ liệu, tối đa 1 MiB, 1–512 ký tự/review. Dùng dấu nháy kép bao quanh câu chứa dấu phẩy hoặc xuống dòng. Không đưa thông tin cá nhân hay dữ liệu không được phép lên cụm.
3. Gán đúng một nhãn đã duyệt: joy, sadness, fear, anger, disgust, surprise, contempt, no_emotion. CSV của Bulk Analysis không có nhãn nên không thể dùng trực tiếp. Kiểm tra thử file thiếu cột hoặc dùng neutral: phải báo lỗi, không có DAG Run mới.
4. Đối chiếu tổng dòng, trùng trong file, trùng nguồn được bảo vệ, phân bố từng nhãn và SHA-256 của file. Hai nhãn khác nhau cho cùng câu trong file sẽ làm hỏng cả batch. Kiểm tra trùng dùng chuẩn hóa Unicode NFKC, chữ thường theo casefold và khoảng trắng, không phát hiện diễn đạt lại cùng ý. Cảnh báo một nhãn vượt 50% chỉ để người dùng rà lại, không phải đánh giá chất lượng nhãn.
5. **Trigger Training** sau khi xem trước. Mỗi preview dùng một lần, hết hạn sau một giờ. Chế độ CSV dùng 50.000 + N dòng mới, không cộng thêm 100 dòng tổng hợp. Chế độ mẫu cũ vẫn 50.000 + 100. Không dùng tập test để train hay chọn model.
6. Theo dõi Training History → Airflow (validate, train, gate, register). So khớp DAG Run ID, MLflow run, upload_sha và uploaded_rows. Airflow success có nghĩa là hoàn tất pipeline, không có nghĩa là model đạt gate.
7. Vào Review in Model Hub → kiểm tra đúng tier, SHA, số dòng, Accuracy, Macro-F1 và phiên bản Production đối chiếu. Trên 407 mẫu validation, mỗi metric không được giảm quá 0,01 tuyệt đối. Blocked không được Promote. Candidate chưa nhận traffic; việc phát hành là thao tác riêng, ảnh hưởng toàn hệ thống, không riêng workspace. Dừng trước Promote khi thử nghiệm.

## Mã và vận hành

- main: `backend/services/training_csv.py` kiểm tra toàn file; `backend/services/mlops.py` kiểm tra quyền, workspace và liên hệ trainer. POST /api/datasets/preview (multipart file, query project_id và tier) → source; POST /api/train chỉ gửi mã source trong dataset_source, project_id và tier. Frontend: `features/training/TrainingUpload.tsx`, `hooks/useTraining.ts`, `features/model-management/RegistryScreen.tsx`.
- deploy: `k8s/overlays/gcp-harbor/{upload_batch,trainer}.py`. Basic ghép ma trận thưa rồi fit lại TF-IDF + Logistic Regression; Pro và VIP trích đầu vào lớp cuối, đối chiếu softmax rồi chỉ cập nhật head. Không lưu nội dung review trong metadata, MLflow hay Git. Không đưa dữ liệu nhạy cảm vào tên file. Dấu vân tay và đặc trưng vẫn là dữ liệu nhạy cảm: giữ PVC và backup riêng. Preview chưa dùng được dọn định kỳ sau khi hết hạn; feature của batch đã nhận lưu với run để truy vết.
- Chạy từ gốc WSL. Biến GITOPS là đường dẫn đến bản checkout nhánh deploy. Lệnh đầu chỉ xác minh checksum và tính số dấu vân tay; chỉ dùng cờ cài đặt sau khi xác nhận đúng cụm và PVC. Cài một lần cho release 50K, không cài lại mỗi lần upload.

```bash
./.mlops-venv/bin/python scripts/lifecycle/install_upload_index.py
./.mlops-venv/bin/python scripts/lifecycle/install_upload_index.py --install-kubeconfig "$KUBECONFIG"
./.mlops-venv/bin/python -m pytest backend/tests -q
npm --prefix frontend run typecheck
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:e2e -- --project=desktop --project=mobile
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 ./.mlops-venv/bin/python scripts/lifecycle/check_upload.py "$GITOPS/k8s/overlays/gcp-harbor"
```

Kiểm tra offline dùng trọng số và các ma trận riêng trên máy train, thư mục tạm và hai câu kiểm thử, không ghi MLflow hay chạm Production. Khi gặp 410, chọn lại file; nếu Airflow bận, đợi run trước xong. Nếu mất kết nối khi gửi lệnh train, kiểm tra History trước khi thử lại.
