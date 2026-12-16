# Training Management — nạp dữ liệu đã duyệt

## Thao tác và kiểm tra

1. Đăng nhập qua mạng nội bộ bằng admin hoặc AI engineer. Chọn Basic, Pro hoặc VIP. Batch mặc định và Upload labeled CSV không yêu cầu chọn workspace (gửi `project_id=0`). Chỉ Workspace Dataset mới có Select Workspace. Đổi nguồn hoặc tier sẽ hủy preview đang chọn.
2. Download CSV template là tệp chỉ có header `text,emotion`. Lưu UTF-8 (có thể có BOM), 1–250 dòng dữ liệu, tối đa 1 MiB, 1–512 ký tự/review. Dùng dấu nháy kép bao quanh câu chứa dấu phẩy hoặc xuống dòng. Không đưa thông tin cá nhân hay dữ liệu không được phép lên cụm.
3. Gán đúng một nhãn đã duyệt: joy, sadness, fear, anger, disgust, surprise, contempt, no_emotion. CSV của Bulk Analysis không có nhãn nên không thể dùng trực tiếp. Kiểm tra thử file thiếu cột hoặc dùng neutral: phải báo lỗi, không có DAG Run mới.
4. Đối chiếu tổng dòng, trùng trong file, trùng nguồn được bảo vệ, phân bố từng nhãn và SHA-256 của file. Hai nhãn khác nhau cho cùng câu trong file sẽ làm hỏng cả batch. Kiểm tra trùng dùng chuẩn hóa Unicode NFKC, chữ thường theo casefold và khoảng trắng, không phát hiện diễn đạt lại cùng ý. Cảnh báo một nhãn vượt 50% chỉ để người dùng rà lại, không phải đánh giá chất lượng nhãn.
5. **Trigger Training** sau khi xem trước. Mỗi preview dùng một lần, hết hạn sau một giờ. Chế độ CSV dùng 50.000 + N dòng mới, không cộng thêm 100 dòng tổng hợp. Chế độ mẫu cũ vẫn 50.000 + 100. Không dùng tập test để train hay chọn model.
6. Theo dõi Training History → Airflow (validate, train, gate, register). So khớp DAG Run ID, MLflow run, upload_sha và uploaded_rows. Airflow success có nghĩa là hoàn tất pipeline, không có nghĩa là model đạt gate.
7. Vào Review in Model Hub → kiểm tra đúng tier, SHA, số dòng, Accuracy, Macro-F1 và phiên bản Production đối chiếu. Trên 407 mẫu validation, mỗi metric không được giảm quá 0,01 tuyệt đối. Blocked không được Promote. Candidate chưa nhận traffic; việc phát hành là thao tác riêng, ảnh hưởng toàn hệ thống, không riêng workspace. Dừng trước Promote khi thử nghiệm.

## Workspace Dataset — dùng review của ứng dụng

1. Trong Monitoring của workspace, mở Human-in-the-Loop Audit. Đọc từng câu, giữ nhãn đúng hoặc chọn nhãn khác, rồi bấm **Confirm** cho từng câu. Đổi nhãn chưa phải xác nhận; **Undo** bỏ xác nhận đang chờ. Chọn **Submit … Reviews**, chọn **New dataset** → nhập tên → **Create dataset**, hoặc **Add to existing** → chọn đúng tập trong workspace → **Add reviews**. Mỗi workspace có thể có nhiều tập. Ví dụ: chọn tập đang có 96 câu, thêm 7 câu mới không trùng sẽ thành 103. Câu trùng cùng nhãn bị bỏ qua, trùng khác nhãn báo lỗi. Có thể lưu nhiều đợt vào cùng tập, tối đa 250 câu, mỗi câu 1–512 ký tự. Bước lưu chưa train. Chỉ dùng nội dung được phép đóng góp cho model dùng chung.
2. Vào Training Management → chọn tier → **Workspace Dataset → Select Workspace → Audited dataset → Preview batch**. Workspace ở navbar không thay đổi. Nếu không có batch, quay lại bước 1. Chỉ lấy dữ liệu đã duyệt, không dùng thẳng Live Predictions Log. Batch cũ không có người xác nhận phải duyệt lại. Cần **ít nhất 100 câu đã xác nhận trong một batch của cùng workspace**, và sau khi loại trùng trong batch, dữ liệu 50K, validation và test vẫn phải còn ít nhất 100 câu. Nếu thiếu, quay lại bước 1 và lưu thêm cùng tên batch.
3. Kiểm tra số dòng sau lọc, tám nhãn và SHA-256 của snapshot. Không dùng thêm 100 mẫu mặc định. Đổi workspace, batch hoặc tier thì phải xem trước lại. Nếu sửa batch sau preview, chọn Preview batch lại để lấy phiên bản mới. Khi bấm Trigger Training, backend kiểm tra quyền, workspace, người dùng, tier, thời hạn preview và so lại checksum với batch hiện tại. Thay đổi batch buộc preview lại. Chỉ dùng snapshot đã xem.
4. Training History và Model Hub hiển thị ID workspace cùng tên batch qua mã snapshot. Quyền Promote vẫn riêng; model phát hành dùng chung. Để kiểm thử mà không thay đổi model, dừng tại preview.

## Mã và vận hành

- `GET /api/datasets/workspace?project_id=…` và `POST /api/datasets/workspace/preview` (project_id, dataset_name, tier) dùng `backend/services/workspace_training.py`. Mã snapshot bao gồm project, batch và checksum CSV chuẩn hóa; metadata lưu ở MongoDB `training_sources`. `training_previews` lưu mã băm của vé có thời hạn, không lưu câu gốc. Thử nghiệm: 99 dòng → Preview bị khóa và API trả 422; 100 dòng nhưng trùng một câu → 422; đủ 100 hợp lệ → mở Trigger Training. Quy tắc 100 chỉ áp dụng cho Workspace Dataset. Trainer nhận cùng cấu trúc dữ liệu với CSV.
- Trước khi triển khai, sao lưu MongoDB và kiểm tra index của `training_datasets`. Bootstrap tạo unique index `training_per_workspace` theo project_id, source, dataset_name, text trước khi bỏ ràng buộc cũ `text_1_dataset_name_1` nếu khớp đúng cấu hình. Không xóa tài liệu dữ liệu.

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
