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
python3 scripts/lifecycle/switch_bundle.py 50k
```

Phải có đúng hai node `mlops-k3s-demo-server` và `mlops-k3s-demo-agent` Ready, Argo Synced + Healthy, không có pending release. Không có `--execute` thì chỉ kiểm tra. Nếu đang ở 15K v1, chạy `python3 -u scripts/lifecycle/switch_bundle.py 50k --execute` và đợi Verified. Nếu là candidate đang Production, rollback v1 trước (mục 4). Đừng chuyển bản trong lúc CI hoặc Airflow đang chạy.

## 2. Kiểm tra 50K: Instant Analysis và Bulk Analysis

1. Chọn **Global View**. Dashboard → Global AI Gateway → Auto Apply → Apply Globally. F5 kiểm tra vẫn chọn Auto Apply. Nếu đang ở workspace khác, cấu hình project có thể ghi đè global. Chọn Current Production ở Instant Analysis.
2. Nếu cần xem JSON: F12 → Network → Fetch/XHR → chỉ chọn request `predict` → Response. Chỉ quay Response của câu giả lập.
3. Nhập lần lượt hai câu, mỗi lần nhấn **Extract**, đợi kết quả trước khi đổi câu.

| Câu | Điểm Basic xấp xỉ | Đường đi mong đợi | Kết quả cuối |
|---|---:|---|---|
| App is so bad | 0,98465 | basic | basic, anger |
| Too many ads. | 0,55677 | basic → vip | vip, no_emotion trong lần thử |

Đọc `routing.basic_score`, `threshold`, `attempted_tiers`, `final_tier`, `model_version`, `status`. Điểm Basic là max xác suất lớp của **lần dự đoán đầu** chưa hiệu chỉnh, không phải accuracy. So sánh số gốc trước khi làm tròn: từ 0,95 trở lên dừng ở Basic, thấp hơn gọi VIP. Nếu VIP trả kết quả thì `confidence` ở ngoài là điểm VIP. Ngưỡng chỉ áp dụng cho Basic 50K; 15K vẫn thử VIP khi còn thời gian. Lỗi Basic → thử VIP; VIP lỗi + đã có Basic hợp lệ → HTTP 200 degraded; cả hai không dùng được → 503. Đừng tắt pod thật khi quay. Timeout mỗi tier tối đa 3s trong ngân sách 5s, không phải cam kết HTTP luôn dưới 5s.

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

Mở [CI ứng dụng](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49532319294) → xem build, publish, commit deploy. Mở [workflow model](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49532338005) → xem các dòng Verified và digest Harbor. Đây là hai luồng riêng: push main build ứng dụng; model được train local và import MLflow, workflow model chạy có chủ đích, công cụ switch cập nhật GitOps. Không cần push thêm lúc quay.

MLflow → experiment K3s-single-emotion-50k-v1 → bốn model và một run policy Auto Apply. Trong Model Registry tìm Emotion-50K-basic, pro, vip, router (cùng tiền tố Emotion-50K-). Phiên bản 1 của từng tên **khác** Basic-Emotion-15k-Demo v1. Trọng số là artifact native cho runtime của project, không phải endpoint pyfunc. Router được mount bằng Secret riêng. Harbor → mlops/model-service → đối chiếu digest với Argo → Deployment → Image và lệnh:

```bash
kubectl -n mlops-sentiment get deploy model-service model-pro model-vip -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image'
kubectl -n argocd get app mlops-sentiment-gcp -o 'custom-columns=REV:.status.sync.revision,SYNC:.status.sync.status,HEALTH:.status.health.status'
```

Không kết luận model đã deploy từ trạng thái READY của MLflow. Phải thấy đúng digest, Argo đồng bộ, pod Ready và API trả đúng version.

## 4. Test hai màn hình Training Management và Model Hub

Đây là bài demo Basic **15K + 100 mẫu tổng hợp**, không phải retrain 50K. Hai luồng dùng chung dịch vụ nên chuyển phiên bản cho toàn cụm, báo người đang test trước khi chuyển. Giữ nguyên dữ liệu, không sửa Secret, không bật prune/force. Quay đoạn này sau khi đã ghi hình serving 50K.

Terminal B:

```bash
python3 -u scripts/lifecycle/switch_bundle.py 15k --execute
python3 -u scripts/lifecycle/release.py --execute --count 2
```

Đợi Verified 15k rồi giữ operator mở cho 2 yêu cầu (Promote, Rollback). Nếu chỉ còn Rollback, dùng `--count 1`. Không chạy nhiều operator. Operator không phải dịch vụ chạy thường trực. Không có nó thì nút trên web chỉ tạo yêu cầu queued.

1. **Mốc gốc**: Model Hub → chọn workspace ID 1. Xác nhận Basic-Emotion-15k-Demo v1 Production. Dashboard Global View → Manual → Basic → Apply Globally, gửi “Great app”, xem model_version = single-15k-v1. Manual để tránh đọc nhầm version của VIP.
2. **Training Management** → chọn cùng workspace → chọn “15K + 100 labeled synthetic reviews”, Basic → Trigger Training **một lần**. Không dùng log 627 dòng hay URL tự nhập. Ghi ID demo_… và đối chiếu Training History sau khoảng 15s. Airflow UI → retrain_basic → chọn đúng ID → validate → train → gate → register. Mỗi lần fit lại 15.100 mẫu, không cộng dồn; 407 mẫu validation đứng riêng. Không gửi raw review lên cloud.
3. **Quality Gate**: MLflow → K3s-basic-lifecycle → xem accuracy, macro_f1 và gate. Cả hai metric không được giảm quá 0,01 tuyệt đối so với v1. DAG thành công chưa đồng nghĩa được promote. Nếu Blocked thì dừng; giữ v1 và xem lý do, không hạ ngưỡng.
4. **Promote**: Model Hub → chọn lại workspace → chọn đúng vN mới tạo, Candidate → Promote → xác nhận. Ghi nhận ID. Theo dõi Actions “Build Basic candidate”, Harbor, commit deploy, Argo rồi terminal báo `Verified /predict basic-demo-vN` và `Release verified`. Refresh Model Hub, vN Production. Extract lại “Great app”, kiểm tra `model_version=basic-demo-vN`, MLflow alias champion trỏ vN. Nhãn có thể giống trước, version mới là bằng chứng.
5. **Rollback**: chỉ sau khi đã verified, bấm Rollback ở v1 và xác nhận. Chờ terminal báo Verified /predict single-15k-v1, alias champion về 1, thử lại “Great app”. Rollback tái dùng digest gốc, không cần build mới.
6. **Kết thúc**: sau khi operator chạy đủ 2 yêu cầu, trở về 50K, vào Dashboard → Auto Apply → Apply Globally. Lặp lại hai câu ở mục 2.

```bash
python3 -u scripts/lifecycle/switch_bundle.py 50k --execute
python3 scripts/lifecycle/release.py
```

Nếu lỗi: không bấm lại khi queued. Xem pending bằng lệnh không cờ, xác nhận đúng ID. Nếu operator đã thoát mà còn một yêu cầu chưa giải quyết, kiểm tra Actions/Argo trước khi chạy lại với --count 1. Nếu GitOps chưa Synced/Healthy, xử lý lỗi trước khi chuyển bản. Không thay alias thủ công. Nếu vừa đổi bundle mà các trang hiển thị bản cũ, chờ rollout xong rồi Ctrl+F5 và chọn lại đúng workspace.

**Bằng chứng để đối chiếu nếu cần:** Airflow `demo_a57295f6a6ad4b9fb4da756cb5ef58aa` tạo v4. Lượt kiểm tra lại [build v4](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49533918060), [promote 7986691](https://github.com/hieummt05/MLOps_Deployment/commit/79866911aefb9b37bb6222155472070d2a3c6243), [rollback 5218e38](https://github.com/hieummt05/MLOps_Deployment/commit/5218e388490f23194a5cfa7848e08914a41594d2). Dùng ID mới khi tự quay, không chọn theo số v4 cố định. Digest image 50K: `sha256:12001bc9bddb0dc345ea5ac9cac3192cd6c8a6ca746c9f90e33433d26ea3541a`. Nếu chuyển bundle đúng lúc HPA đổi số pod, có thể phải đợi Argo trở về Healthy rồi chạy lại. Nếu Git đã cập nhật, chạy lệnh không --execute để kiểm tra trước.

## 5. Kịch bản quay 5–6 phút

| Thời gian | Thao tác và lời thoại gợi ý |
|---|---|
| 00:00–00:40 | Mở commit main, Actions, Harbor, Argo và MLflow. “CI đóng gói ứng dụng. Với model, nhóm kiểm tra chất lượng, xác thực trọng số và ghim image bằng digest trong nhánh deploy. Argo CD đồng bộ xuống K3s.” |
| 00:40–01:35 | Dashboard → hai câu ở mục 2. “Cùng một cấu hình Auto Apply, Basic đủ điểm thì dừng. Với câu thứ hai Basic chưa đạt 0,95 nên backend chuyển sang VIP.” Zoom vào Attempted, Served by và Basic score. |
| 01:35–02:10 | Analysis → CSV → Auto Routing → History. “Router chọn trước một trong ba model cho từng dòng. Đây không phải chạy ba model rồi lấy điểm cao nhất.” |
| 02:10–02:35 | Hiện chữ **Chuyển sang bài thử vòng đời Basic 15K** và cắt đoạn đợi chuyển bản. Quay v1 và dự đoán Manual Basic làm mốc. |
| 02:35–03:35 | Training → Trigger Training → Airflow → MLflow. “Dữ liệu bổ sung là 100 mẫu tổng hợp có nhãn. Chúng em so candidate trên 407 mẫu validation, không dùng dự đoán chưa duyệt làm nhãn.” |
| 03:35–04:40 | Model Hub → Promote → Actions → GitOps → Argo → gọi lại cùng câu. “Người vận hành duyệt candidate; operator chỉ xác nhận sau khi service trả đúng phiên bản.” Hiện vN và digest, cắt thời gian đợi nhưng giữ ID run. |
| 04:40–05:30 | Rollback → gọi lại v1. “Nếu có sự cố, hệ thống khôi phục phiên bản đã kiểm chứng, không phải train lại.” Đưa cụm về 50K và quay một lần Auto Apply kết thúc. |

**Số liệu offline để trả lời hội đồng**, không gọi là benchmark tải GCP: trên 813 mẫu thường, Auto Apply đúng 665/813, VIP-only 662/813. Auto Apply dừng ở Basic 233 lần, gọi VIP 580 lần. Chưa chứng minh tiết kiệm 28,66% chi phí hay giảm latency tương ứng. Validation và test thường thiếu disgust. 50K là dữ liệu có AI hỗ trợ, không phải toàn bộ được người gán lại. Nếu mở Evidently, nói rõ snapshot demo, không phải cảnh báo drift trực tiếp.

Sau khi quay, kiểm tra không còn rollout hoặc job đang chạy, lưu video và ID bằng chứng. Chủ cụm tự dừng VM khi không cần dùng; đóng trình duyệt hoặc tunnel không dừng VM.
