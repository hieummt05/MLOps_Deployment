# Demo Basic 15K trên GCP

Phạm vi: Basic dùng chung mọi workspace, không phải dữ liệu riêng theo project.
Mỗi lần bấm tạo **một lần fit mới từ V1 + đúng 100 mẫu tổng hợp**.
Không cộng dồn, không dùng dự đoán làm nhãn. Pro, VIP và Router không bị phát hành lại.
Airflow và Model Hub quản lý Basic; ba run kia vẫn ở experiment 15K trong MLflow.
Không commit ma trận, kubeconfig, mật khẩu hay token.

## Chuẩn bị trước khi quay

1. Bật Tailscale. Từ WSL mở checkout main chứa scripts/lifecycle.
2. Kiểm tra kubeconfig và tunnel đang trỏ đúng hai node mlops-k3s-demo-server/agent.
   Dùng phiên gh của tài khoản có quyền chạy Actions và ghi nhánh deploy.
3. Chạy ở terminal riêng, giữ mở suốt lúc quay:

```bash
kubectl get nodes
kubectl -n argocd get app mlops-sentiment-gcp
gh auth status
python3 scripts/lifecycle/release.py
python3 -u scripts/lifecycle/release.py --execute --count 2
```

Lệnh đầu chỉ xem hàng chờ. Lệnh sau chờ tối đa 30 phút mỗi lượt và xử lý
hai yêu cầu đã xác nhận từ UI (Promote, Rollback). Không chạy hai operator.
Không có operator thì yêu cầu chỉ ở queued, chưa đổi phiên bản. Không copy
kubeconfig, mật khẩu quản trị hay PAT sang máy người quay.

## Trình tự

- Dashboard → Manual Basic. Gửi "Great app", xem Network → predict → model_version.
- Training → chọn workspace → Basic → Trigger Training. Airflow UI → retrain_basic.
  Xem validate → train → gate → register. Training History tự tải lại sau 15s.
- MLflow → K3s-basic-lifecycle → đối chiếu V1 và candidate trên 407 mẫu validation.
  Tiêu chí demo: accuracy và macro-F1 8 lớp đều không giảm quá 0,01 tuyệt đối
  so với V1; thiếu lớp disgust trong validation. Không kết luận cải thiện chỉ vì pass.
  DAG thành công không đồng nghĩa model đạt gate. Blocked không được phát hành.
- Model Hub → chọn workspace → chọn đúng version → Promote → xác nhận thay đổi
  cho toàn hệ thống. Đợi GitHub Actions, Harbor, Argo CD. Không bấm lại khi queued.
- Kiểm tra version mới qua Manual Basic, MLflow alias champion, GitOps digest.
  Chỉ sau khi operator báo verified mới chọn Rollback ở V1 và kiểm tra lại.
- Evidently → Basic V1 | 407 validation vs 100 synthetic predictions.
  Jensen-Shannon > 0,10 là ví dụ drift phân bố dự đoán, không phải giảm accuracy
  hay cảnh báo live. Tạo snapshot mới nếu muốn bằng python3 scripts/lifecycle/drift.py.
  Không tự retrain khi drift: người vận hành kiểm tra rồi chủ động xác nhận.

Nếu build thất bại, giữ V1, xem Actions và chạy lại đúng job sau khi khắc phục.
Nếu rollout lỗi, kiểm tra cả Argo, trạng thái pod và endpoint trước khi tiếp tục.
Không sửa stage thủ công. Khi restart operator với yêu cầu chưa xử lý xong,
script tìm lại run theo ID, không thay manifest nếu nội dung đã đúng.

## Test local

```bash
python3 scripts/lifecycle/test_release.py
# Với frontend production build đang chạy tại 127.0.0.1:3100:
node scripts/lifecycle/test-ui.cjs
```

test-ui.cjs mock API, không dùng làm bằng chứng deploy. prepare.py chỉ dành
cho bootstrap nội bộ với nguồn đã xác minh. Không tạo lại ổ hoặc thay ma trận
trong khi demo. File chứa đặc trưng băm vẫn là dữ liệu nhạy cảm.

## Kiểm tra cả hai màn hình bằng Playwright

Trong thư mục main, cài dependencies frontend và Chromium trước khi kiểm thử.
Chỉ dùng tài khoản demo trên cluster đã được kiểm tra; workspace 1 phải tồn tại.
Terminal 1: `kubectl -n mlops-sentiment port-forward --address 127.0.0.1 svc/frontend 18471:8501`.
Terminal 2: nhập JWT ứng dụng của chính bạn (không phải mật khẩu) bằng read -s.
Không ghi JWT vào mã, tham số hay video.

```bash
read -rs -p 'Demo JWT: ' DEMO_TOKEN
node scripts/lifecycle/live-ui.cjs inspect <<< "$DEMO_TOKEN"
unset DEMO_TOKEN
```

Chế độ inspect chỉ kiểm tra giao diện, mặc định không gửi lệnh thay đổi.
Thay inspect bằng train, promote N hoặc rollback 1 để nhấn nút thật. Chỉ làm
khi chủ động chạy bài demo, operator đã sẵn sàng và không có rollout đang chạy.
Nếu muốn giữ V1 sau khi quay, đừng tắt terminal operator trước khi rollback
đã được xác minh. Không quay token, mật khẩu, thông tin cá nhân hay dataset gốc.

## Phân biệt minh chứng

| Phần | Minh chứng |
|---|---|
| Train | dag_run_id và bốn task thành công; MLflow run có 15.100 dòng |
| Gate | Macro-F1 và accuracy so với V1; giảm trên 1 điểm phần trăm bị chặn |
| Phát hành | ID trên UI, run Actions, digest Harbor, commit deploy chỉ thay Basic |
| Phục vụ | ArgoCD Synced + Healthy, /predict trả version và hash của đúng candidate |
| Phục hồi | V1 trở lại, alias champion = 1 và digest Basic khớp trước demo |
| Drift | Snapshot tổng hợp, không phải luồng theo dõi liên tục |

Lệnh kiểm tra từ terminal:

```bash
kubectl -n mlops-sentiment rollout status deployment/model-service
kubectl -n mlops-sentiment get deploy model-service model-pro model-vip -o 'custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image'
kubectl -n argocd get app mlops-sentiment-gcp
gh run list -R hieummt05/MLOps_Deployment --workflow basic_release.yml -L 3
```
