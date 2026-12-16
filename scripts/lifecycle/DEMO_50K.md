# SentimentAI trên GCP · Kịch bản quay hai video độc lập

**Bản sửa 12 lỗi — chỉ diễn tập đọc khi nghiệm thu.** Các bước đổi global, push, trigger training, promote và rollback bên dưới là kịch bản quay có điều kiện, không phải lệnh chạy trong lượt QA này. Dùng clip đã ghi nếu chưa được phép thay đổi. Không quay API key, mã mời, JWT, nội dung review thật.

- **Video 1, lời thoại B02–B03:** “Instant chỉ phục vụ bản Production. Phiên bản trên thẻ kết quả do model thực sự trả về. Auto Apply có thể dừng tại Basic hoặc chuyển VIP; model score không phải xác suất dự đoán đúng.”
- **Video 1, B06–B09:** “Bulk chọn một tier cho mỗi dòng. Kết quả lưu trong History tại nơi hiển thị ở Save to, không cộng vào Monitoring. HTML bao quát toàn nguồn hiện tại, CSV chỉ gồm dữ liệu theo bộ lọc.”
- **Video 2, M03–M04, thao tác:** Mở Model Hub, ghi đúng tên model và version. So với GET /api/models/compare ở cùng cặp tên + version, không quay headers. Quay lại History và chỉ phiên bản thực dùng trong dự đoán.
- **Video 2, lời thoại:** “Hai model đều có thể có phiên bản số một. Hệ thống tra theo tên và số phiên bản để không lấy nhầm metrics. Macro-F1 là trung bình F1 của từng lớp, không phải Weighted-F1. Dấu gạch ngang là chưa đo, không phải bằng không. Prediction log không tự động là dữ liệu có nhãn chuẩn.”

[Checklist 20 mục, bằng chứng và hướng dẫn tự test](NGHIEM_THU_50K.md)

| Video | Thời lượng sau dựng | Người quay | Người đọc |
|---|---:|---|---|
| [1 · Instant, Bulk, Compare và Monitoring](#video-1) | 6:10 | [Thao tác B01–B09](#1a-thao-tác) | [Lời thoại B01–B09](#1b-lời-thoại) |
| [2 · CI/CD, retrain, promote và rollback](#video-2) | 9:30 | [Thao tác M01–M11](#2a-thao-tác) | [Lời thoại M01–M11](#2b-lời-thoại) |

**Một file hướng dẫn, xuất hai video riêng.** Mỗi video bắt đầu từ 00:00 và có mở bài, kết bài riêng. Người quay làm theo phần A. Người thu âm mở phần B, tìm đúng mã cảnh và chỉ đọc phần trích dẫn. Nếu quay một mình, ghi màn hình trước rồi thu tiếng theo kết quả thật.

**Thứ tự đề xuất:** quay video 1 khi Basic v1 đang phục vụ, khôi phục cấu hình ban đầu, sau đó quay video 2. Không quay đồng thời vì hai video dùng chung cụm demo. Không cần chạy thử lại cả quy trình nếu đã có đủ cảnh. [Xử lý sự cố phát hành](#2c-xử-lý-sự-cố) · [Đối chiếu khi diễn tập](#phụ-lục).

---

## Video 1

**Instant, Bulk, Compare và Monitoring**

**Thời lượng sau dựng: 6 phút 10 giây.** Quay độc lập trên [SentimentAI](https://mlops-demo.tail054908.ts.net:31000/). Không cần terminal, quyền quản trị cụm hay video 2. Người quay dùng phần A; người thu âm dùng phần B theo mã B01–B09. Chỉ đọc đoạn có dấu trích dẫn.

**Chuẩn bị ngoài khung hình**

- Kết nối Tailscale, đăng nhập bằng tài khoản được phép đổi Global AI Gateway. Nhờ người vận hành xác nhận Basic 50K v1 đang phục vụ, không có rollout và không ai đang dùng chung cấu hình cho buổi quay khác. Ghi lại chế độ và tier ban đầu để hoàn tác.
- Chuẩn bị `bulk_demo_50.csv` trong `C:\Users\Dell\Downloads` (WSL: `/mnt/c/Users/Dell/Downloads/bulk_demo_50.csv`). Nếu quay trên máy khác, gửi kèm đúng file này. File có một cột `text` và 50 câu. Giữ nguyên thứ tự, không sắp xếp lại. Mở sẵn file và Dashboard, không quay đăng nhập, Headers, token hay thư mục cá nhân.
- Nếu có quyền phân tích nhưng không được đổi cấu hình, nhờ người quản trị đặt Auto Apply trước, bỏ B02 và bước lưu ở B03. Trang Bulk vẫn chọn chế độ riêng. Mỗi lần phân tích ghi lịch sử thật.
- Các điểm số, tier và nhãn trong lời thoại là kết quả tham khảo của v1. Quay thao tác trước, sửa lời thoại theo hình thật rồi mới thu tiếng.

### 1A. Thao tác

#### B01 · 00:00–00:25 · Một câu, hai cách chọn model

1. Mở **Dashboard → Global View**, thu gọn cửa sổ chat và các tab khác. Để thấy Instant Analysis và Global AI Gateway.
2. Nhập `Too many ads.` nhưng chưa gửi. Mở `bulk_demo_50.csv`, chỉ vào câu giống hệt ở **dòng dữ liệu thứ 5** (ô **A6** trong Excel vì A1 là tiêu đề). Trở lại Dashboard.
3. Giữ khung hình 2 giây với tiêu đề “Instant Analysis và Bulk Analysis”.

#### B02 · 00:25–01:00 · Instant Analysis · Manual

1. Trong **Global AI Gateway**, bấm **Manual → Basic → Apply Globally**. Chờ thông báo thành công. Thao tác này đổi cấu hình dùng chung của cụm demo.
2. Ở **Instant Analysis**, chỉ vào nhãn **Production** (chỉ đọc, không còn danh sách chọn version). Giữ nguyên `Too many ads.` → **Extract**. Đợi kết quả trước khi chuyển chế độ.
3. Chỉ vào **Predicted emotion**, **Serving details → Model tier: basic** và phiên bản. Không cần tìm đường đi hai tầng ở chế độ Manual.

#### B03 · 01:00–01:45 · Auto Apply · Dừng ở Basic

1. Bấm **Auto Apply → Apply Globally**. Chờ lưu, F5 và xác nhận Auto Apply vẫn được chọn ở Global View.
2. Thay nội dung bằng `App is so bad` → **Extract**. Đưa lần lượt con trỏ đến **Basic score**, **Threshold**, **Attempted**, **Served by**.
3. **Lưu hình A** với câu, nhãn và đường đi. Trên v1, kết quả tham khảo: `anger`, điểm khoảng 0,985 ≥ 0,95, chỉ có `basic`. Nếu khác, đọc đúng kết quả thực tế.

#### B04 · 01:45–02:35 · Auto Apply · Chuyển sang VIP

1. Không đổi chế độ. Nhập lại chính xác `Too many ads.` (có dấu chấm) → **Extract**. Chờ hoàn tất.
2. **Lưu hình B:** trên v1, điểm Basic khoảng 0,557 < 0,95; **Attempted: basic → vip**, **Served by: vip**. Đặt cạnh hình A. Nhãn quan sát trước đây là `no_emotion`; không coi đó là nhãn chuẩn.
3. Nếu cần thêm bằng chứng, mở F12 → Network → Fetch/XHR từ trước khi bấm Extract. Chỉ quay **Response** của `predict` → `routing`. Chỉ vào `basic_score` thay vì `confidence` của model cuối.
4. Nếu thấy **Used fallback result**, dùng lời thoại dự phòng ở phần 1B, cảnh B04. Không tắt pod để tạo lỗi.

#### B05 · 02:35–03:10 · Bulk Analysis · Cố định một model cho cả file

1. Mở **Analysis → Bulk Analysis → Choose CSV File**. Chọn `bulk_demo_50.csv` trong Downloads. Xác nhận đúng tên trước khi chạy và chỉ dòng **Save to: Global View · History only**. Nếu đang ở workspace, hãy quay lại Global View trước cảnh này.
2. Chọn **Manual → Basic** trong **Serving Mode** của trang này → **Analyze Dataset**. Không bấm Apply Globally.
3. Chờ **50 of 50 rows processed**. Quay **Basic tier (fixed)** và bộ đếm Basic 50, Pro 0, VIP 0. Giữ hình 3 giây trước khi chạy lượt tiếp theo. Có thể cắt đoạn chờ, không bấm gửi lần nữa.

#### B06 · 03:10–04:05 · Bulk Analysis · Auto Routing theo từng dòng

1. Giữ nguyên `bulk_demo_50.csv`. Nếu tên file biến mất, chọn lại đúng file đó. Bấm **Auto Routing → Analyze Dataset**. Chờ **50 of 50 rows processed** và tiêu đề **Auto Routing · one model per review**.
2. Chỉ ba bộ đếm và đọc số đang hiển thị. Tham khảo khi chạy offline với router 50K v1: **Basic 22, Pro 13, VIP 15**. Tổng phải bằng 50. Rê chuột từ dòng 1 (`Great app`) qua dòng 2 (`Really? It's good…`) đến dòng 5 để minh họa ba tier.
3. **Lưu hình C:** phóng to dòng dữ liệu thứ 5, `Too many ads.`, và cột Tier. Đặt cạnh hình B của Instant. Nếu kết quả thực tế không phải Pro, thay tên khi đọc.
4. Chỉ tám nhóm cảm xúc và một nhãn trên từng dòng. Không dùng phân bố dự đoán làm bằng chứng về độ chính xác.

#### B07 · 04:05–04:40 · Xuất kết quả và trả lời câu hỏi mở đầu

1. Khi kết quả **Auto Routing** vẫn đang hiển thị, bấm **Download CSV**. Mở file vừa tải, phóng to `text`, `emotion`, `tier`, `path`, `router_version`. Kiểm tra đúng file qua `mode=router`.
2. Tìm `Too many ads.` trong cột `text` của file xuất (dòng dữ liệu thứ 5 nếu chưa sắp xếp). Chỉ `path` và `tier`: cả hai phải ghi cùng một model, `escalations=0`. Cắt về hai hình B và C, giữ 3 giây.
3. Kết màn hình bằng hai dòng phụ đề: “Instant: Basic dự đoán trước” và “Bulk: Router chọn trước”.

### 1B. Lời thoại

#### B01 · 00:00–00:25 · Một câu, hai cách chọn model

> Cùng một câu “Too many ads”, nếu em nhập trực tiếp và nếu em tải lên trong file CSV thì hệ thống có chọn cùng một mô hình không? Trong video này, em sẽ dùng chính câu đó để so sánh hai cách định tuyến. Mình sẽ xem cả nhãn cảm xúc lẫn đường đi của yêu cầu.

#### B02 · 00:25–01:00 · Instant Analysis · Manual

> Trước tiên em chọn thủ công Basic để có kết quả đối chiếu. Khi bấm Apply Globally, em lưu lựa chọn cho các yêu cầu dùng cấu hình chung. Bây giờ em gửi câu đầu tiên. Ở bên phải, Model tier cho biết Basic đã xử lý câu này. Trong chế độ Manual, dù điểm thấp thì hệ thống cũng không tự chuyển sang VIP.

#### B03 · 01:00–01:45 · Auto Apply · Dừng ở Basic

> Em chuyển sang Auto Apply. Sau khi tải lại trang, lựa chọn này vẫn được giữ. Bây giờ em thử câu “App is so bad”. Basic trả về nhãn anger với điểm khoảng 0,985, cao hơn ngưỡng 0,95. Dòng Attempted chỉ có Basic, nghĩa là backend dừng ngay sau lần dự đoán đầu. Điểm ở đây là mức tự tin của Basic với riêng câu này, không phải tỷ lệ chính xác của model trên cả bộ dữ liệu.

#### B04 · 01:45–02:35 · Auto Apply · Chuyển sang VIP

> Em giữ nguyên chính sách và quay lại câu “Too many ads”. Lần này, điểm Basic khoảng 0,557, thấp hơn ngưỡng. Backend mới gọi thêm VIP. Attempted hiển thị cả hai model đã thử, còn Served by cho biết model nào thực sự cung cấp kết quả cuối. So với lúc em chọn Manual, đầu vào không đổi nhưng đường xử lý đã thay đổi. Nhờ đó, hệ thống có thể dành VIP cho những câu mà Basic chưa đủ tự tin.

**Dự phòng nếu VIP lỗi và màn hình báo fallback — đọc thay cho đoạn trên:**

> Hệ thống đã thử cả hai tầng nhưng không lấy được kết quả dùng được từ VIP. Vì Basic đã trả một dự đoán hợp lệ, backend giữ kết quả đó và đánh dấu degraded. Nếu cả hai đều không có kết quả hợp lệ thì API trả lỗi 503, không tự gán nhãn trung tính.

#### B05 · 02:35–03:10 · Bulk Analysis · Cố định một model cho cả file

> Tiếp theo em tải lên một file gồm 50 bình luận. Đầu tiên, em chọn Manual và cố định Basic cho cả file. Màn hình cho thấy đã xử lý đủ 50 dòng, cả 50 đều do Basic phục vụ. Bây giờ em sẽ giữ nguyên file và chỉ thay đổi cách chọn model để so sánh.

#### B06 · 03:10–04:05 · Bulk Analysis · Auto Routing theo từng dòng

> Với Auto Routing, hệ thống đọc từng bình luận rồi chọn một trong ba model để dự đoán cảm xúc. Trong lần chạy này, Basic xử lý 22 dòng, Pro xử lý 13 dòng và VIP xử lý 15 dòng. Tổng cộng vẫn là 50. Đây là số dòng từng model nhận, không phải số câu đoán đúng.
>
> Mình cùng xem dòng thứ năm, “Too many ads”. Khi em nhập trực tiếp, hệ thống đã thử Basic rồi mới gọi VIP. Còn trong file này, router chọn thẳng Pro. Mỗi dòng chỉ được gửi tới một model dự đoán cảm xúc, không cần chạy cả ba rồi so điểm.

#### B07 · 04:05–04:40 · Xuất kết quả và trả lời câu hỏi mở đầu

> File kết quả lưu cả nhãn, model xử lý và đường đi của từng câu. Quay lại câu hỏi ban đầu: cùng một nội dung không nhất thiết được xử lý bởi cùng một model. Instant Analysis dùng kết quả đầu tiên của Basic để quyết định có cần VIP hay không. Bulk Analysis quyết định trước model nào sẽ xử lý từng dòng. Đó là khác biệt chính giữa hai chế độ tự động.

### Kiểm tra trước khi gửi video 1

- [ ] Có hai hình Instant: dừng ở Basic và thử cả hai tầng, hoặc đã giải thích đúng trường hợp lỗi. Hình Bulk sử dụng **cùng câu** để so sánh.
- [ ] Cả hai lượt đều xử lý đủ 50/50. File xuất Auto Routing có 50 dòng dữ liệu ngoài tiêu đề. Mỗi dòng có một nhãn, một tier. Số đọc trong lời thoại khớp với bộ đếm trên video.
- [ ] Đã khôi phục cấu hình ban đầu trong Global AI Gateway và bấm Apply Globally nếu đã thay đổi. Không gửi kèm log thật.

---

### B08–B09 · Quay thêm Compare và Monitoring (khoảng 90 giây)

**Thao tác B08:** Giữ Global View → Compare. Nhập lại “Too many ads.”, bấm Run Benchmarking. Quay ba thẻ Basic, Pro, VIP, đặc biệt tên version, Inference và HTTP total. Không chọn model bằng cách lấy score lớn nhất.

**Lời B08:** “Ở đây em cố ý gửi cùng một câu tới ba model song song để quan sát kết quả. Khác với Bulk, mỗi câu được chạy ba lần. Inference là thời gian model xử lý; HTTP total còn tính thời gian giao tiếp. Một model offline không làm mất hai thẻ còn lại.”

**Thao tác B09:** Tạo workspace thử → Public App, mở hướng dẫn, chọn App Store và nhập 324684580. Vào Automation Hub, Sync, chỉ lần lượt Collected, Processed, Inserted, Updated, Skipped và Failed. Chạy lại một lần để chỉ ra review giữ nguyên. Không hứa toàn bộ 50 dòng đều được thêm mới. Sau khi có dữ liệu mở Monitoring → Data Source & Processing. Chọn một cảm xúc để tải CSV, sau đó Download Report và mở HTML offline. Chỉ vào tám nhãn và tổng toàn nguồn; CSV mới chịu bộ lọc. Chuyển strategy sang Custom API, xác nhận trạng thái trống. Quay lại History, che nội dung thật. Gửi một câu tổng hợp bằng công cụ test Webhook. Chờ xử lý rồi mở lại Monitoring.

**Lời B09:** “Review công khai lấy theo thị trường Mỹ, có giới hạn nguồn. Biểu đồ nhóm theo ngày đăng chứ không theo lúc đồng bộ. Khi đổi nguồn, hệ thống chuyển sang phiên mới và ngừng ghi vào phiên cũ. Lịch sử cũ vẫn tra được, nhưng không còn tính vào biểu đồ hiện tại.”

**Lời thoại bổ sung B09:** “Mỗi nguồn có một mã phiên. Khi thay nguồn, biểu đồ chỉ dùng phiên mới. Dữ liệu cũ vẫn tra được tại History của workspace. Số review mới được ghi là Inserted, còn Updated là các bản ghi đã có được cập nhật. Mẫu không đổi và còn dùng đúng cấu hình model được bỏ qua.”

## Video 2

**CI/CD và vòng đời Basic 50K trên GCP**

**Thời lượng sau dựng: 9 phút 30 giây** nếu gate cho phép phát hành. Video độc lập, từ commit ứng dụng đến khôi phục model. Không cần chạy video 1, tải CSV hoặc đổi Global AI Gateway. Phần A dành cho người thao tác, phần B là lời thoại theo cùng mã M01–M11. Phần C dùng khi có lỗi.

### Chuẩn bị ngoài khung hình

1. Người vận hành và người thuyết trình thống nhất giờ quay. **Train, Promote và Rollback là thao tác thật. Basic được dùng chung cho mọi workspace.** Không quay song song với video 1. Chỉ người có quyền mới thao tác với GitHub và cụm.
2. Bật hai VM GCP, kết nối Tailscale. Mở [Frontend](https://mlops-demo.tail054908.ts.net:31000/), [MLflow](https://mlops-demo.tail054908.ts.net:31002/), [Argo CD](https://mlops-demo.tail054908.ts.net:31003/), [Harbor](https://mlops-demo.tail054908.ts.net:31004/), [Evidently](https://mlops-demo.tail054908.ts.net:31005/), [Airflow](https://mlops-demo.tail054908.ts.net:31006/) và [Actions](https://github.com/hieummt05/MLOps_Deployment/actions). GitHub là repo private. Nếu thiếu quyền, quay phần quản trị trên màn hình của người vận hành.
3. Đăng nhập trước, tắt thông báo. Không quay Headers, token, Secret, mật khẩu, lệnh đăng nhập hoặc review thật. Mở sẵn tab Model Hub, Training và các công cụ. Chỉ chọn workspace demo khi đến bước Training.
4. Các mốc dưới đây là thời gian sau dựng. Cắt đoạn chờ bằng phụ đề “Đã rút gọn thời gian chờ”, giữ ID của cùng một lượt chạy. Không nối kết quả của hai lần train. Chỉ đọc đoạn trích dẫn, thay phần trong ngoặc vuông bằng số thật.

#### Terminal A và B — kết nối cụm và kiểm tra yêu cầu chờ

Nếu đã có tunnel đang hoạt động thì dùng lại. Nếu chưa có, mở WSL:

```bash
cd "/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/terraform/gcp"
export PATH="$HOME/google-cloud-sdk/bin:$PATH"
bash scripts/cluster.sh connect
```

Giữ A mở. Terminal B, dán dòng export đúng với đường dẫn tạm **vừa in ở A**, không lấy đường dẫn từ phiên cũ:

```bash
export KUBECONFIG=/tmp/THAY_BANG_THU_MUC_VUA_IN/config
cd "/home/administrator/HK2_2025-2026/Đồ án chuyên ngành"
kubectl get nodes
kubectl -n argocd get app mlops-sentiment-gcp
kubectl -n mlops-sentiment get pods
gh api user --jq .login
kubectl -n mlops-sentiment get deploy release-operator
```

Kiểm tra đủ hai node `mlops-k3s-demo-server`, `mlops-k3s-demo-agent` Ready, đúng app `mlops-sentiment-gcp`, không có yêu cầu chờ, không có lần train hoặc rollout đang chạy. Chỉ quay trọn vòng nếu Basic v1 Production, Argo CD **Synced + Healthy**. Nếu sai, xem phần C trước. Operator đã chạy trên K3s, kiểm tra READY 1/1.

#### Terminal C — bằng chứng trước và sau phát hành

Mở terminal WSL thứ ba, dùng lại đúng hai dòng `export KUBECONFIG=…` và `cd …` của terminal B. Dán cả khối để định nghĩa hàm dưới đây một lần. **Gọi `check_basic` ở M03, M09 và M10**. Hàm gửi câu tổng hợp “Great app” trực tiếp tới Basic từ trong cụm; đây là phép kiểm tra dịch vụ, không đi qua frontend hay bộ định tuyến.

```bash
check_basic() {
  kubectl -n argocd get app mlops-sentiment-gcp -o 'custom-columns=REV:.status.sync.revision,SYNC:.status.sync.status,HEALTH:.status.health.status' || return 1
  kubectl -n mlops-sentiment get deploy model-service -o 'custom-columns=READY:.status.readyReplicas,IMAGE:.spec.template.spec.containers[0].image' || return 1
  kubectl -n mlops-sentiment exec deploy/basic-training -- python -B -c '
import requests
r = requests.post("http://model-service:8000/predict",
                  params={"review":"Great app","project_id":"default"}, timeout=8)
r.raise_for_status()
p = r.json()
print("Tier:", p["tier"], "Version:", p["model_version"], "Labels:", p["emotion_labels"])
'
}
```

Ghi lại ba khung hình của **cùng phép thử**. Nếu không truy cập được terminal, để người vận hành ghi hình phần này. Không chia sẻ kubeconfig.

Ghi nhanh các giá trị sau ra giấy hoặc ghi chú riêng. Thay phần trong ngoặc vuông khi đọc; **vN** là phiên bản mới thực tế, không mặc định là v2.

| Ghi gì? | Lấy ở đâu? | Đối chiếu với đâu? |
|---|---|---|
| Bản gốc và digest gốc | Model Hub v1, check_basic ở M03 | Sau rollback phải khớp cả hai |
| `demo_…` | Thông báo Airflow queued | DAG Run ID và **tên** run trong MLflow |
| MLflow Run ID và vN | Run MLflow → phiên bản thuộc Emotion-50K-basic | Source Run của vN, dòng Candidate trong Model Hub |
| Mã yêu cầu phát hành | Model Hub → Deploy History | Log Reconcile model releases trên Actions |
| Digest mới và commit deploy | Actions: Published; terminal: GitOps | Image trên model-service và revision trên Argo CD |

### 2A. Thao tác

#### M01 · 00:00–00:25 · Đặt vấn đề: build xong đã là phát hành chưa?

1. Mở **Model Hub** trực tiếp từ Global View, không cần chọn workspace. Để hai bảng **Version Control** và **Deploy History** trong khung hình.
2. Chỉ vào dòng Production, dừng 2 giây. Chèn tiêu đề “Vòng đời Basic 50K: từ commit đến rollback”. Chưa bấm Promote.

#### M02 · 00:25–01:25 · CI/CD ứng dụng: GitHub Actions → Harbor → Argo CD

1. Mở [lượt CI ứng dụng đã chạy](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49536215087). Chỉ vào commit, mở job **harbor**, lần lượt chỉ các bước kiểm tra manifest, build, publish và cập nhật nhánh deploy. Không cần push mới.
2. Mở [nhánh deploy](https://github.com/hieummt05/MLOps_Deployment/tree/deploy/k8s/overlays/gcp-harbor), chọn `kustomization.yaml`. Chỉ vào một image có `@sha256:`. Nếu đã có commit mới hơn, nói rõ đây là cấu hình hiện tại, không gán nó cho lượt CI cũ.
3. Sang Harbor → project **mlops** → chọn repository tương ứng. Chỉ vào digest. Sang Argo CD → **mlops-sentiment-gcp** → xem revision, Sync Status và Health. Mở cây tài nguyên, chỉ frontend, backend và model-service.

**Giữ hình:** 3 giây ở revision và hai trạng thái. Nếu đang OutOfSync, nói đúng trạng thái hiện tại, không đọc như đã đồng bộ.

#### M03 · 01:25–02:10 · Chốt phiên bản gốc trong MLflow và trên cụm

1. Mở lại **Model Hub**. Tìm `v1 · Emotion-50K-basic`, kiểm tra **Production**. Bấm **MLflow UI → Model registry** → tìm `Emotion-50K-`. Chỉ bốn tên Basic, Pro, VIP, Router. Mở Basic v1, đối chiếu alias `champion` và Source Run.
2. Nếu cần giải thích bộ gốc, mở [workflow đóng gói 50K đã chạy](https://github.com/hieummt05/MLOps_Deployment/actions/runs/49532338005). Phân biệt workflow này với CI ứng dụng M02.
3. Tại terminal C, chạy `check_basic`. Chụp **hình A**: digest gốc, `Tier: basic`, `Version: single-50k-v1`. Nếu sai, dừng và xác minh trước khi train.

#### M04 · 02:10–03:00 · History và Evidently: dữ liệu nào được dùng để train?

1. Mở **History → Intelligence Logs**. Chỉ vào cột Version ở History; lọc Instant rồi Bulk và chỉ tổng số dòng. Chuyển trang, chọn Download All với dữ liệu thử để minh họa xuất toàn bộ kết quả đã lọc. Không bấm gửi lô HITL ở lượt kiểm tra chỉ đọc. Chỉ quay một dòng nếu đã xác nhận đó là dữ liệu giả lập. Nếu có dữ liệu thật, che toàn bộ phần nội dung hoặc bỏ cảnh bảng.
2. **Model Hub → Evidently**. Nếu có báo cáo `Basic 50K V1 | 407 validation vs 100 synthetic predictions`, chỉ hai nhóm phân phối và kết quả thực tế. Nếu không có, bỏ đoạn lời thoại Evidently, không tạo số liệu minh họa.
3. Mở **Training**, dừng ở tên bộ mẫu đã được duyệt. Chưa bấm Trigger.

#### M05 · 03:00–03:50 · Training Management: gửi một yêu cầu retrain

1. **Training → Select Workspace…** → chọn workspace demo. Kiểm tra tiêu đề **Training Management**, dòng mô tả 50.000 + 100 và 407 mẫu validation.
2. Chọn **50K + 100 labeled synthetic reviews** và **Basic**. Kiểm tra Training History không có lượt đang queued/running. Nếu có, theo dõi lượt đó, không gửi trùng.
3. Bấm **Trigger Training** một lần. Giữ thông báo `Airflow queued: demo_…` trên màn hình và ghi lại ID trước khi chuyển tab.
4. Trong **Training History**, tìm dòng **Airflow (Training)** đúng thời điểm → **View Logs**. Nếu trình duyệt chặn tab mới, mở **Airflow UI** → `retrain_basic` và chọn đúng Run ID vừa ghi.

**Giữ hình:** mã `demo_…` ở ứng dụng và cùng mã trong Airflow. Lần quay lại có thể tạo version mới dù dữ liệu giống nhau.

#### M06 · 03:50–04:40 · Airflow: theo dõi cùng một DAG Run

1. Trong DAG **retrain_basic** mở lượt chạy vừa tạo, chọn chế độ xem đồ thị hoặc danh sách task. Chỉ theo chiều mũi tên từ trái sang phải.
2. Nếu giao diện hiện tên tự sinh, đối chiếu bằng bảng sau. Không cần mở toàn bộ log.

| Tên có thể thấy | Ý nghĩa | Điều cần chỉ trên hình |
|---|---|---|
| `step` | validate | Kiểm tra mã băm và kích thước hai ma trận |
| `step__1` | train | Fit Basic và tạo trọng số mới |
| `step__2` | gate | Chấm candidate và so với v1 trên cùng validation |
| `step__3` | register | Ghi kết quả, trọng số và trạng thái gate vào MLflow |

3. Quay vài giây khi train đang chạy. Cắt chờ, trở lại **đúng Run ID** khi bốn task đã xong. Nếu task đỏ, dừng ở task đó và làm theo phần C.

**Giữ hình:** trạng thái DAG và bốn task. Chuyển sang MLflow sau khi thấy trạng thái cuối.

#### M07 · 04:40–05:50 · Quality Gate và Model Registry

1. Mở **MLflow UI → Experiments → K3s-single-emotion-50k-v1 → Runs**. Tìm theo tên `demo_…` của M05. Mở run, ghi lại **Run ID của MLflow**. ID này khác tên run và khác ID phát hành.
2. Trong **Parameters**, chỉ `base_version=single-50k-v1`, `rows=50100`, `synthetic_rows=100`, `validation_rows=407`, `gate`. Trong **Metrics**, đọc `accuracy`, `macro_f1`. Nếu cần giải thích Auto Apply, xem thêm `early_count` và `early_wrong`.
3. Dùng số bên dưới để đối chiếu nhanh; gate so sánh số gốc, không dùng phần trăm làm tròn trên UI.

| Chỉ số | Basic v1 trên 407 mẫu | Mức sàn xấp xỉ | Candidate vừa chạy |
|---|---:|---:|---|
| Accuracy | 0,76904 (313/407) | 0,75904 | Đọc giá trị thật |
| Macro-F1 | 0,39937 | 0,38937 | Đọc giá trị thật |

4. **Model registry → Emotion-50K-basic** → chọn version có Source Run khớp Run ID vừa ghi. Ghi số **vN**. Quay lại **Model Hub** → tìm đúng vN trong **Version Control**. Không chọn chỉ vì nó đứng đầu bảng.

**Lưu ý khi bảo vệ:** validation dùng lại để chọn ngưỡng và kiểm tra gate, không phải tập test độc lập. 407 mẫu này không có mẫu thật của lớp disgust, nên không kết luận mô hình đã nhận diện tốt đủ tám lớp.

**Điểm quyết định:** chỉ tiếp tục M08 nếu `gate=pass` và đúng vN hiện **Candidate**. Nếu **Blocked**, quay nút bị khóa và `check_basic` xác nhận v1. Đọc kết bài nhánh chặn tại M07 rồi dừng. Không đổi ngưỡng, không dùng version khác. Nếu UI và MLflow mâu thuẫn, chưa kết luận.

#### M08 · 05:50–07:05 · Promote: duyệt yêu cầu và theo dõi image mới

1. Mở Model Hub, không chọn workspace. Chọn tab Basic, chỉ đúng vN vừa train ở M07. Đối chiếu Run ID trong MLflow. Nếu có yêu cầu đang xử lý hoặc baseline không còn là v1 thì dừng.
2. Bấm **Promote** đúng một lần. Hộp thoại ghi vN và phạm vi mọi workspace. Xác nhận; giữ hình Deploy History với trạng thái Queued.
3. Mở GitHub Actions → **Reconcile model releases**. Runner kiểm tra định kỳ theo lịch 5 phút; để quay ngay có thể bấm **Run workflow → main** một lần khi runner rảnh. Không chạy operator cũ ở WSL.
4. Mở job reconcile, đối chiếu mã yêu cầu, dòng Verified candidate (SHA trọng số), Published (digest image) và revision khi Verifying. Không đọc hai SHA như cùng một loại.
5. Trong Harbor → mlops → model-service, kiểm tra digest. Trên GitHub chọn nhánh deploy, mở commit release mới: chỉ dòng pin:basic đổi; Pro, VIP, Router không đổi.

**Giữ hình:** trạng thái queued → mã yêu cầu → digest → commit. Nếu thời gian ngắn, ưu tiên digest và commit thay cho việc cuộn toàn bộ log.

#### M09 · 07:05–08:00 · Chứng minh phiên bản mới đang phục vụ

1. **Argo CD → mlops-sentiment-gcp**. Đối chiếu revision với commit vừa ghi, chờ **Synced + Healthy**. Mở Deployment **model-service**, kiểm tra pod mới Ready. Ghi lại revision và digest.
2. Quay cửa sổ Deploy History: Verifying → Success. Nếu mạng chậm có thể bỏ lỡ trạng thái ngắn; không bấm Promote lại.
3. Giữ nguyên Model Hub, không nhấn F5. Kiểm tra **vN Production**, v1 có nút **Rollback**, **Deploy History** ghi lượt chuyển v1 → vN thành công. Trong MLflow kiểm tra alias `champion` trỏ vN.
4. Tại terminal C chạy lại `check_basic`. **Lưu hình B:** khớp `Tier: basic`, `Version: single-50k-vN`, digest mới và revision mới. Nếu không khớp, dừng ở đây và xem phần C.

#### M10 · 08:00–09:00 · Rollback về đúng bản gốc

1. Nói rõ đây là **diễn tập**, không có sự cố thật. Sau M09, kiểm tra Deploy History đã Success và v1 hiện Rollback.
2. Mở **Model Hub → dòng v1 → Rollback**. Hộp thoại phải ghi **v1**. Xác nhận một lần. Theo dõi lượt Rollback trong Actions như M08, rồi lấy **commit GitOps mới**.
3. Sang Argo CD. Chờ revision mới **Synced + Healthy**; kiểm tra digest Basic trùng digest gốc ở M03. Đợi bước kiểm tra `/predict` hoàn tất.
4. Quan sát Model Hub tự cập nhật, kiểm tra v1 Production và hai lượt trong Deploy History. Kiểm tra MLflow `champion=1`. Tại terminal C chạy lại `check_basic`. **Lưu hình C:** revision khác M03 nhưng digest trùng M03 và API trả `single-50k-v1`. Giữ cả hai chiều trong Deploy History 3 giây.

#### M11 · 09:00–09:30 · Kết video bằng ba lần kiểm tra

1. Dựng ba hình **A → B → C**: trước khi cập nhật, sau Promote, sau Rollback. Cắt cùng vị trí để nhìn rõ version và phần đầu digest.
2. Đặt phụ đề “v1 → [vN thực tế] → v1”. Kết ở Deploy History của cùng buổi quay. Chỉ dùng cảnh này khi cả ba lần kiểm tra khớp.

### 2B. Lời thoại

#### M01 · 00:00–00:25 · Đặt vấn đề: build xong đã là phát hành chưa?

> Nếu GitHub Actions hiện dấu tích xanh, liệu người dùng đã nhận kết quả từ model mới chưa? Để trả lời, em sẽ theo dõi một phiên bản Basic từ khi được huấn luyện, qua bước kiểm tra chất lượng, đến lúc phục vụ trên GCP. Cuối cùng, em sẽ diễn tập đưa hệ thống về phiên bản ban đầu.

#### M02 · 00:25–01:25 · CI/CD ứng dụng: GitHub Actions → Harbor → Argo CD

> Đây là một lượt CI đã chạy khi nhóm đẩy code lên main. GitHub Actions kiểm tra cấu hình, đóng gói dịch vụ rồi đẩy image lên Harbor. Chuỗi sau sha256 giúp nhóm xác định chính xác image nào được chọn. Thay vì sửa từng pod, pipeline cập nhật cấu hình trên nhánh deploy. Argo CD theo dõi nhánh này và đồng bộ xuống K3s. Synced cho biết trạng thái cụm khớp với Git; Healthy cho biết các tài nguyên được đánh giá là khỏe. Để biết model có trả lời đúng phiên bản hay không, mình vẫn phải gọi thử.

#### M03 · 01:25–02:10 · Chốt phiên bản gốc trong MLflow và trên cụm

> Bộ 50K ban đầu được huấn luyện ở máy local rồi đăng ký trong MLflow. MLflow lưu các lần huấn luyện, chỉ số và phiên bản; Harbor lưu image chạy dịch vụ. Trong bốn model đã đăng ký, hôm nay em chỉ cập nhật Basic. Em gửi câu thử trực tiếp tới dịch vụ và nhận đúng phiên bản v1. Đây là mốc để đối chiếu sau khi nâng cấp và sau khi khôi phục.

#### M04 · 02:10–03:00 · History và Evidently: dữ liệu nào được dùng để train?

> Trong History, mỗi dòng cho biết mô hình đã dự đoán gì. Nhưng một dự đoán được ghi lại đầy đủ vẫn có thể sai. Nếu lấy nó làm nhãn đúng rồi đưa trở lại bộ train, mình có thể lặp lại lỗi cũ. Vì thế, phần bổ sung hôm nay là một trăm ví dụ tổng hợp có nhãn xác định trước.

**Chỉ đọc khi có báo cáo Evidently:**

> Báo cáo này so sánh phân phối nhãn Basic dự đoán trên hai nhóm dữ liệu. Nếu thấy chênh lệch, nhóm có lý do để kiểm tra thêm, chứ chưa thể kết luận accuracy giảm. Đây là báo cáo tại một thời điểm. Lần huấn luyện tiếp theo do người vận hành chủ động kích hoạt.

#### M05 · 03:00–03:50 · Training Management: gửi một yêu cầu retrain

> Bản gốc dùng 50.000 mẫu. Em bổ sung 100 ví dụ đã có nhãn rồi fit lại Basic trên 50.100 mẫu để vẫn học từ dữ liệu cũ. Mỗi lần chạy đều bắt đầu từ cùng bộ gốc, nên bấm lại không làm số mẫu tăng lên 50.200. Riêng 407 mẫu validation không tham gia fit. Thông báo queued ở đây chỉ xác nhận Airflow đã nhận yêu cầu. Em dùng mã này để theo dõi đúng lượt chạy.

#### M06 · 03:50–04:40 · Airflow: theo dõi cùng một DAG Run

> Airflow điều phối thứ tự công việc. Bước đầu kiểm tra bộ dữ liệu, bước thứ hai huấn luyện, bước thứ ba đánh giá và bước cuối lưu phiên bản để truy vết. Trong lúc train, hệ thống vẫn dùng Basic v1 để phục vụ. Ngay cả khi cả bốn bước xanh, em vẫn chưa khẳng định model mới đủ điều kiện phát hành. Một bản không đạt cũng cần được lưu để nhóm xem lại nguyên nhân.

> Vậy quyết định cho phép phát hành nằm ở đâu?

#### M07 · 04:40–05:50 · Quality Gate và Model Registry

> Accuracy cho biết tỷ lệ câu đoán đúng. Macro-F1 tính F1 riêng cho từng nhãn rồi lấy trung bình, nên mỗi nhãn có trọng số như nhau. Gate của bản demo yêu cầu cả hai chỉ số không giảm quá 0,01 so với v1. Ví dụ, nếu accuracy giảm hai điểm phần trăm thì dù macro-F1 tăng, bản đó vẫn bị chặn. Ở lượt này, accuracy là [đọc số], macro-F1 là [đọc số] và gate báo [đọc trạng thái].

**Nếu pass:**

> Bản này đủ điều kiện để người vận hành cân nhắc phát hành. Đạt gate không có nghĩa là tốt hơn ở mọi nhãn, và v1 vẫn đang phục vụ cho tới khi em duyệt.

**Nếu blocked — kết video tại đây:**

> Pipeline đã hoàn thành nhưng ứng viên không đạt tiêu chí. Hệ thống giữ bản đang chạy thay vì tự động thay thế nó. Đây là tình huống gate ngăn một bản không đạt đi vào phục vụ.

#### M08 · 05:50–07:05 · Promote: duyệt yêu cầu và theo dõi image mới

> Em đang duyệt đúng phiên bản vừa được kiểm tra. Nút Promote tạo yêu cầu, còn chương trình điều phối phát hành chạy trên K3s. Runner GitHub Actions nhận yêu cầu đã ký để lấy đúng trọng số từ MLflow, kiểm tra mã băm và đóng gói image mới cho Basic. Image được đẩy lên Harbor. Sau đó chương trình cập nhật digest trong nhánh deploy. Pro, VIP và Router không được huấn luyện hay phát hành lại trong bước này.

#### M09 · 07:05–08:00 · Chứng minh phiên bản mới đang phục vụ

> Đây là bước em dùng để phân biệt một bản đã build xong với một bản thực sự phục vụ. Revision của Argo CD khớp commit vừa tạo. Sau khi pod sẵn sàng, chương trình gọi thử endpoint và đối chiếu phiên bản cùng mã băm trọng số, rồi mới cập nhật alias champion. Bây giờ em gửi lại đúng câu ban đầu. Kết quả do Basic trả về, nhưng phiên bản đã đổi từ v1 sang [đọc vN]. Nhãn có thể giữ nguyên; điều em đang kiểm tra là request đã đi vào đúng phiên bản.

#### M10 · 08:00–09:00 · Rollback về đúng bản gốc

> Giả sử sau khi phát hành, nhóm nhận được phản hồi bất thường. Em sẽ diễn tập khôi phục bản đã kiểm chứng. Lần này hệ thống dùng lại image v1, không phải huấn luyện hoặc build lại. Điểm đáng chú ý là Git có một commit mới để ghi nhận thao tác rollback, nhưng digest image lại trùng với lúc bắt đầu. Khi thử lại cùng câu, Basic đã trả về phiên bản v1. Bản ứng viên vẫn được lưu để nhóm phân tích sau.

#### M11 · 09:00–09:30 · Kết video bằng ba lần kiểm tra

> Ba lần gọi đều sử dụng cùng một câu thử. Lần đầu Basic trả lời bằng v1, lần tiếp theo bằng [đọc phiên bản], và sau rollback lại là v1. Như vậy, dấu tích xanh ở bước build chỉ là một phần của quá trình. Nhóm xác nhận phát hành bằng phiên bản mà dịch vụ thực sự trả về và có thể truy ngược tới lần huấn luyện, image và commit tương ứng.

### 2C. Xử lý sự cố

| Dấu hiệu | Kiểm tra và xử lý |
|---|---|
| Không thấy dataset hoặc bảng version trống | Chỉ kiểm tra workspace nếu thiếu dataset trong Training. Model Hub dùng chung toàn hệ thống. Kiểm tra đăng nhập và kết nối Tailscale. Nếu thấy “No active 50K version detected”, dừng phát hành và kiểm tra endpoint Basic. |
| Trigger bị khóa hoặc bấm rồi chưa thấy run | Kiểm tra đúng batch, Training History và Airflow trước khi thử lại. Nếu đã có ID thì theo dõi đúng ID đó. Không bấm tiếp để “làm mới”. |
| Airflow báo failed | Xem task lỗi đầu tiên, không quay log có thông tin nhạy cảm. Chưa có Candidate đã xác minh thì không Promote. |
| Argo Healthy nhưng OutOfSync | Mở Diff, kiểm tra revision và tài nguyên lệch. Ví dụ, ConfigMap cũ có thể còn khi tắt Prune. Operator yêu cầu cả Synced và Healthy. Không tự bật Prune, Force, xóa tài nguyên hay bấm Promote để thử khắc phục. |
| Web báo queued | Kiểm tra runner online và workflow Reconcile model releases. Nếu runner đang build ứng dụng, chờ job hoàn tất. Không tạo lệnh Promote trùng. |
| Actions thành công nhưng version chưa đổi | So digest, commit deploy, revision Argo và rollout. Chờ xác minh API. Nếu operator lỗi sau khi Git đã đổi thì trạng thái có thể chưa đồng nhất; không tự đổi alias hay xóa pending. |
| Phiên bản khác với yêu cầu | Xác nhận `check_basic` đang gọi đúng model-service, kiểm tra lại digest và revision theo M09. Không tuyên bố thành công chỉ vì pod Ready. |

**Bàn giao video 2 — nếu phát hành và rollback thành công:**

- [ ] Basic v1 Production, alias champion = 1, digest bằng ban đầu; không còn job train hoặc rollout dở dang.
- [ ] Operator đã xử lý hai yêu cầu, không có lệnh chờ trên Model Hub.
- [ ] Lưu video, mã DAG, MLflow Run ID, vN, digest và hai commit. Kiểm tra video không lộ thông tin đăng nhập hay review thật.

**Nếu không phát hành:** Khi gate chặn, ghi “Blocked, chưa phát hành” thay cho hai lượt Promote/Rollback. Nếu chưa xác minh xong, ghi đúng bước đang dừng.

## Phụ lục

**Đối chiếu video 1 — `bulk_demo_50.csv`.** Kết quả tham khảo khi chạy **offline** với trọng số 50K v1, không phải số đo mới trên GCP. Dùng kết quả thực tế của buổi quay nếu khác. Cột “Dòng” không tính tiêu đề.

| Dòng | Nội dung nhận diện | Tier do router chọn | Nhãn dự đoán |
|---:|---|---|---|
| 1 | Great app | Basic | joy |
| 2 | Really? It's good but the music stops… | VIP | anger |
| 3 | I'm not sure if App is so bad | Basic | anger |
| 4 | I finally finished my first German lesson… | VIP | joy |
| 5 | Too many ads. | Pro | no_emotion |

- **Theo tier:** Basic 22 + Pro 13 + VIP 15 = 50. **Theo nhãn:** joy 9, sadness 5, fear 2, anger 7, disgust 1, surprise 3, contempt 2, no_emotion 21.
- File chỉ chứa văn bản, không có nhãn chuẩn để tính accuracy. Dòng 3 không phải nguyên văn `App is so bad`; dùng dòng 5 để so sánh cùng đầu vào giữa Instant và Bulk.

Đọc `routing.basic_score`, `threshold`, `attempted_tiers`, `final_tier`, `model_version`, `status`. Điểm Basic là max xác suất lớp của **lần dự đoán đầu** chưa hiệu chỉnh, không phải accuracy. So sánh số gốc trước khi làm tròn: từ 0,95 trở lên dừng ở Basic, thấp hơn gọi VIP. Nếu VIP trả kết quả thì `confidence` ở ngoài là điểm VIP. Ngưỡng áp dụng cho Basic thuộc họ single-50k-vN, gồm cả candidate sau promote. Lỗi Basic → thử VIP; VIP lỗi + đã có Basic hợp lệ → HTTP 200 degraded; cả hai không dùng được → 503. Đừng tắt pod thật khi quay. Timeout mỗi tier tối đa 3s trong ngân sách 5s, không phải cam kết HTTP luôn dưới 5s.

Để kiểm tra API, mở **Response** của `analyze-csv` → `results[4]` (chỉ số bắt đầu từ 0). Xác nhận `text` là `Too many ads.`, `routing.attempted_tiers` chỉ có một tier và xem `routing.router_version` (bản tham chiếu: `bulk-single-50k-v1`). Không quay Headers.

**Đối chiếu video 2.** Bản retrain chỉ thay Basic. Tại terminal C có thể kiểm tra cả ba Deployment và revision Argo CD ở M03, M09 và M10:

```bash
kubectl -n mlops-sentiment get deploy model-service model-pro model-vip -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image'
kubectl -n argocd get app mlops-sentiment-gcp -o 'custom-columns=REV:.status.sync.revision,SYNC:.status.sync.status,HEALTH:.status.health.status'
```

Không kết luận model đã deploy từ trạng thái READY của MLflow. Phải thấy đúng digest, Argo đồng bộ, pod Ready và API trả đúng version.

**Số liệu offline để trả lời hội đồng**, không gọi là benchmark tải GCP: trên 813 mẫu thường, Auto Apply đúng 665/813, VIP-only 662/813. Auto Apply dừng ở Basic 233 lần, gọi VIP 580 lần. Chưa chứng minh tiết kiệm 28,66% chi phí hay giảm latency tương ứng. Validation và test thường thiếu disgust. 50K là dữ liệu có AI hỗ trợ, không phải toàn bộ được người gán lại. Nếu mở Evidently, nói rõ snapshot demo, không phải cảnh báo drift trực tiếp.

Sau khi quay, kiểm tra không còn rollout hoặc job đang chạy, lưu video và ID bằng chứng. Chủ cụm tự dừng VM khi không cần dùng; đóng trình duyệt hoặc tunnel không dừng VM.
