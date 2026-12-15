# Chạy thử và quay demo SentimentAI trên GCP

**Đích:** K3s demo, namespace `mlops-sentiment`, Argo CD `mlops-sentiment-gcp`. Mặc định sau khi quay: **50K**. Người quay chỉ cần được cấp quyền Tailscale và tài khoản ứng dụng. Người vận hành giữ terminal WSL, GitHub CLI và kubeconfig; không chia sẻ quyền quản trị cụm. Không quay password, JWT, tab Headers, Secrets, nội dung review thật.

## 1. Chuẩn bị trước khi quay

- Bật hai VM GCP, kết nối Tailscale. Mở [Frontend](https://mlops-demo.tail054908.ts.net:31000/), [MLflow](https://mlops-demo.tail054908.ts.net:31002/), [Argo CD](https://mlops-demo.tail054908.ts.net:31003/), [Harbor](https://mlops-demo.tail054908.ts.net:31004/), [Evidently](https://mlops-demo.tail054908.ts.net:31005/), [Airflow](https://mlops-demo.tail054908.ts.net:31006/) và [Actions](https://github.com/hieummt05/MLOps_Deployment/actions). GitHub là repo private. Nếu thiếu quyền, quay phần quản trị trên màn hình của người vận hành.
- Chuẩn bị file [demo50.csv](demo50.csv), 6 câu giả lập, cột `text`. Tên 50 chỉ **phiên bản 50K**, không phải 50 dòng.
- Terminal A, nếu đã có tunnel đang mở thì dùng lại. Nếu chưa có:

```bash
cd "/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/terraform/gcp"
export PATH="$HOME/google-cloud-sdk/bin:$PATH"
bash scripts/cluster.sh connect
```

Giữ A mở. Terminal B, dán dòng export đúng với đường dẫn tạm **vừa in ở A**, không lấy đường dẫn từ phiên cũ:

```bash
export KUBECONFIG=/tmp/THAY_BANG_THU_MUC_VUA_IN/config
cd /home/administrator/gitops-refactor.9CEZf8Qa/main
kubectl get nodes
kubectl -n argocd get app mlops-sentiment-gcp
kubectl -n mlops-sentiment get pods
gh api user --jq .login
python3 scripts/lifecycle/release.py
```

Phải có đúng hai node `mlops-k3s-demo-server` và `mlops-k3s-demo-agent` Ready, Argo Synced + Healthy, không có pending release. Không có `--execute` thì chỉ kiểm tra. Nếu candidate đang Production, xác minh với người vận hành rồi rollback về v1 trước (mục 4). Đừng chuyển bản trong lúc CI hoặc Airflow đang chạy.

## 2. Kiểm tra 50K: Instant Analysis và Bulk Analysis

1. Chọn **Global View**. Dashboard → Global AI Gateway → Auto Apply → Apply Globally. F5 kiểm tra vẫn chọn Auto Apply. Nếu đang ở workspace khác, cấu hình project có thể ghi đè global. Chọn Current Production ở Instant Analysis.
2. Nếu cần xem JSON: F12 → Network → Fetch/XHR → chỉ chọn request `predict` → Response. Chỉ quay Response của câu giả lập.
3. Nhập lần lượt hai câu, mỗi lần nhấn **Extract**, đợi kết quả trước khi đổi câu.

| Câu | Điểm Basic xấp xỉ | Đường đi mong đợi | Kết quả cuối |
|---|---:|---|---|
| App is so bad | 0,98465 | basic | basic, anger |
| Too many ads. | 0,55677 | basic → vip | vip, no_emotion trong lần thử |

Đọc `routing.basic_score`, `threshold`, `attempted_tiers`, `final_tier`, `model_version`, `status`. Điểm Basic là max xác suất lớp của **lần dự đoán đầu** chưa hiệu chỉnh, không phải accuracy. So sánh số gốc trước khi làm tròn: từ 0,95 trở lên dừng ở Basic, thấp hơn gọi VIP. Nếu VIP trả kết quả thì `confidence` ở ngoài là điểm VIP. Ngưỡng áp dụng cho Basic thuộc họ single-50k-vN, gồm cả candidate sau promote. Lỗi Basic → thử VIP; VIP lỗi + đã có Basic hợp lệ → HTTP 200 degraded; cả hai không dùng được → 503. Đừng tắt pod thật khi quay. Timeout mỗi tier tối đa 3s trong ngân sách 5s, không phải cam kết HTTP luôn dưới 5s.

4. Analysis → chọn demo50.csv → **Auto Routing** → Analyze Dataset. Chờ 6/6, phân bố Basic 2, Pro 2, VIP 2. Kiểm tra 8 nhóm cảm xúc; từng dòng chỉ có một nhãn, một tier, `routing.router_version=bulk-single-50k-v1`. Nhấn Download CSV nếu cần. Khác với Auto Apply: Router đọc text trước, chỉ gọi một model cho mỗi dòng, không leo tầng.
5. History → kiểm tra thời điểm và câu vừa gửi; đối chiếu nhãn với Response. Test có tạo bản ghi thật. Không lấy Live Predictions Log làm nhãn đúng để retrain.

Kết quả đối chiếu từ lần chạy GCP (15/12/2026):

| Dòng CSV | Tier | Nhãn model trả |
|---|---|---|
| 1 | Basic | anger |
| 2 | Pro | no_emotion |
| 3 | VIP | sadness |
| 4 | Basic | joy |
| 5 | Pro | anger |
| 6 | VIP | fear |

Đây là dự đoán quan sát được, **không phải nhãn chuẩn**. Ví dụ dòng 5 chỉ mô tả việc nhà phát triển đã trả lời, model lại dự đoán anger. Demo kiểm tra đường đi, không dùng 6 câu để tính accuracy.

## 3. Chứng minh 50K đi từ code tới serving

Mở [CI ứng dụng](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49536215087) → xem build, publish, commit deploy. Mở [workflow model](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49532338005) → xem các dòng Verified và digest Harbor. Đây là hai luồng riêng: push main build ứng dụng; model được train local và import MLflow, workflow model chạy có chủ đích, operator cập nhật GitOps khi duyệt phát hành. Không cần push thêm lúc quay.

MLflow → experiment K3s-single-emotion-50k-v1 → bốn model và một run policy Auto Apply. Trong Model Registry tìm Emotion-50K-basic, pro, vip, router (cùng tiền tố Emotion-50K-). Chỉ Basic tham gia vòng retrain này. Pro, VIP và Router giữ nguyên bản 50K v1.

```bash
kubectl -n mlops-sentiment get deploy model-service model-pro model-vip -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image'
kubectl -n argocd get app mlops-sentiment-gcp -o 'custom-columns=REV:.status.sync.revision,SYNC:.status.sync.status,HEALTH:.status.health.status'
```

Không kết luận model đã deploy từ trạng thái READY của MLflow. Phải thấy đúng digest, Argo đồng bộ, pod Ready và API trả đúng version.

## 4. Test hai màn hình Training Management và Model Hub

**Dùng cùng bản Basic 50K v1 đang phục vụ.** Thao tác phát hành có tác dụng toàn cụm demo, không chỉ workspace đang chọn. Báo người đang dùng trước khi thử. Không cần đổi bundle, không train lại Pro, VIP hoặc Router.

1. **Mốc gốc:** Model Hub → chọn workspace ID 1. Kiểm tra Emotion-50K-basic v1 Production. Dashboard → Global View → Auto Apply → nhập “App is so bad”. Ghi lại `final_tier=basic`, `model_version=single-50k-v1`. Nếu đọc nhầm version của VIP, kiểm tra Manual → Basic với cùng câu, rồi trả về Auto Apply.
2. **Train:** Training → cùng workspace → “50K + 100 labeled synthetic reviews” → Basic → Trigger Training **một lần**. Ghi ID demo_…; kiểm tra Training History và Airflow → retrain_basic → đúng ID → validate → train → gate → register. Mỗi lần fit lại từ 50.000 mẫu đã băm và 100 ví dụ tổng hợp cố định có nhãn, không cộng dồn. Không lấy nhãn dự đoán trong History, không gửi văn bản gốc. 407 mẫu validation tách riêng.
3. **Gate:** MLflow → K3s-single-emotion-50k-v1 → run trùng ID, kiểm tra rows=50100, base_version, gate, accuracy, macro_f1. So với Basic v1 trên **cùng 407 mẫu**, không chỉ số nào được giảm quá 0,01 tuyệt đối. early_count và early_wrong ghi nhận số lần dừng sớm và số lần sai trong nhóm dừng sớm ở ngưỡng 0,95; không phải tiêu chí chặn. DAG thành công không đồng nghĩa được phép promote. Nếu Blocked, giữ v1; không đổi ngưỡng để quay.
4. **Mở operator** tại terminal B, sau khi kiểm tra không có pending request cũ:

```bash
python3 -u scripts/lifecycle/release.py --execute --count 2
```

Giữ mở chờ Promote rồi Rollback (tối đa 30 phút chờ mỗi yêu cầu). Nếu chỉ còn Rollback, dùng `--count 1`. Không chạy nhiều operator. Nút trên web tạo yêu cầu queued, không trực tiếp deploy.

5. **Promote:** Model Hub → cùng workspace → đúng vN mới tạo, Candidate → Promote → xác nhận. Theo dõi Actions “Build Basic candidate”, Harbor, commit deploy và Argo CD. Đợi terminal in `Verified /predict single-50k-vN` và `Release verified`. Làm mới Model Hub, kiểm tra vN Production, Deploy History, MLflow alias champion=vN. Extract lại câu ở bước 1. Nhãn có thể giống trước, **version** mới là bằng chứng.
6. **Rollback:** chỉ sau khi đã verified, bấm Rollback ở v1 và xác nhận. Đợi terminal báo `Verified /predict single-50k-v1`, alias champion về 1, thử lại câu ở bước 1. Rollback dùng lại digest gốc, không cần train hay build lại. Kiểm tra Argo Synced + Healthy và `python3 scripts/lifecycle/release.py` báo No pending release.

Nếu lỗi: kiểm tra ID và trạng thái Actions, rollout model-service, revision Argo và phiên bản thực tế. Không bấm lặp, không xoá pending. Nếu yêu cầu đúng vẫn đang chờ và không có operator nào chạy, sửa nguyên nhân (rerun đúng workflow nếu build lỗi) rồi chạy operator với `--count 1`. Nếu digest hoặc version sai, dừng và kiểm tra trước khi tiếp tục.

## 5. Kịch bản quay 5–6 phút

| Thời gian | Thao tác và lời thoại gợi ý |
|---|---|
| 00:00–00:40 | Mở commit main, Actions, Harbor, Argo và MLflow. “CI đóng gói ứng dụng. Với model, nhóm kiểm tra chất lượng, xác thực trọng số và ghim image bằng digest trong nhánh deploy. Argo CD đồng bộ xuống K3s.” |
| 00:40–01:35 | Dashboard → hai câu ở mục 2. “Cùng một cấu hình Auto Apply, Basic đủ điểm thì dừng. Với câu thứ hai Basic chưa đạt 0,95 nên backend chuyển sang VIP.” Zoom vào Attempted, Served by và Basic score. |
| 01:35–02:10 | Analysis → CSV → Auto Routing → History. “Router chọn trước một trong ba model cho từng dòng. Đây không phải chạy ba model rồi lấy điểm cao nhất.” |
| 02:10–02:35 | Mở Model Hub, đối chiếu v1 Production với version Basic trong Response. “Đây là bản gốc 50K dùng làm mốc so sánh.” |
| 02:35–03:35 | Training → Trigger Training → Airflow → MLflow. “Dữ liệu bổ sung là 100 mẫu tổng hợp có nhãn. Chúng em so candidate trên 407 mẫu validation, không dùng dự đoán chưa duyệt làm nhãn.” |
| 03:35–04:40 | Model Hub → Promote → Actions → GitOps → Argo → gọi lại cùng câu. “Người vận hành duyệt candidate; operator chỉ xác nhận sau khi service trả đúng phiên bản.” Hiện vN và digest, cắt thời gian đợi nhưng giữ ID run. |
| 04:40–05:30 | Rollback → gọi lại v1. “Nếu có sự cố, hệ thống khôi phục phiên bản đã kiểm chứng, không phải train lại.” Xác nhận Basic 50K v1 và quay một lần Auto Apply kết thúc. |

**Số liệu offline để trả lời hội đồng**, không gọi là benchmark tải GCP: trên 813 mẫu thường, Auto Apply đúng 665/813, VIP-only 662/813. Auto Apply dừng ở Basic 233 lần, gọi VIP 580 lần. Chưa chứng minh tiết kiệm 28,66% chi phí hay giảm latency tương ứng. Validation và test thường thiếu disgust. 50K là dữ liệu có AI hỗ trợ, không phải toàn bộ được người gán lại. Nếu mở Evidently, nói rõ snapshot demo, không phải cảnh báo drift trực tiếp.

Sau khi quay, kiểm tra không còn rollout hoặc job đang chạy, lưu video và ID bằng chứng. Chủ cụm tự dừng VM khi không cần dùng; đóng trình duyệt hoặc tunnel không dừng VM.
