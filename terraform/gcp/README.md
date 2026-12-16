# Demo K3s trên Google Compute Engine (WSL)

Chạy ở **bản khóa luận Ubuntu**, từ thư mục `terraform/gcp`. Không cần GKE.
Chưa tạo tài nguyên khi chỉ chạy test. Không dùng chung state với AWS hoặc cluster Docker Desktop.

| Thành phần | Vòng đời |
| --- | --- |
| `bootstrap` | Một lần: bật API, tạo bucket state và bucket model riêng, tùy chọn Artifact Registry. State bootstrap **ở local**, sao lưu riêng và giữ kín. |
| `environments/demo` | State trên GCS. VPC riêng, subnet 10.60.0.0/24, firewall, service account không có role project, 2 VM Debian 12. |
| `modules/k3s` | Startup script ghim phiên bản và SHA-256. Server chạy cả workload, agent chờ lệnh join. Giữ Metrics Server, tắt Traefik và ServiceLB. |
| `scripts/cluster.sh` | Ghép node, kiểm tra, kết nối tạm thời hoặc cài Argo CD. Không tự đồng bộ ứng dụng. |

Một server, không HA. HPA tăng/giảm **pod**, không tăng số VM. Hai VM có IP ngoài tạm thời để tải gói; chỉ cho SSH qua IAP, không mở HTTP, NodePort hay API Kubernetes công khai. Firewall nội bộ cho phép TCP 6443/10250 và UDP 8472 giữa các VM có cùng service account dành riêng cho cụm.

## 1. Kiểm tra local, chưa cần tài khoản GCP

Cần Terraform 1.9 đến trước 2.0 (đã thử 1.15.5), Bash, Python 3, curl. Git giữ hai file lock provider. Tải provider cần Internet, test dùng Google giả lập.

```bash
cd "/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/terraform/gcp"
terraform fmt -recursive -check
for root in bootstrap environments/demo; do
  terraform -chdir="$root" init -input=false -backend=false &&
  terraform -chdir="$root" validate &&
  terraform -chdir="$root" test || break
done
bash -n modules/k3s/startup.sh.tftpl
bash -n scripts/cluster.sh
bash scripts/test-cluster.sh
```

## 2. Trước khi tạo hạ tầng

Cài [Terraform](https://developer.hashicorp.com/terraform/install) và [gcloud CLI](https://cloud.google.com/sdk/docs/install) **trong WSL**. Dùng một project demo riêng đã liên kết Billing. Kiểm tra thủ công loại tài khoản, số credit và ngày hết hạn. Nếu không muốn trả tiền thật, không nâng cấp tài khoản, không chạy apply nếu chưa rõ billing. Budget chỉ cảnh báo.

Người chạy cần quyền bật API, tạo/quản lý bucket, mạng, VM, service account, gắn SA vào VM, và tạo repository nếu dùng. Service Usage API cần sẵn sàng để bootstrap. Dùng [IAP TCP forwarding](https://cloud.google.com/iap/docs/using-tcp-forwarding) và [OS Login](https://cloud.google.com/compute/docs/oslogin/set-up-oslogin): cần quyền đọc VM, IAP Tunnel Resource Accessor, Compute OS Admin Login (sudo), Service Account User trên node SA. Module không tự cấp role cho người dùng.

```bash
export TF_VAR_project_id="thay-bang-project-id"
export TF_VAR_region="asia-southeast1"
gcloud auth login
gcloud auth application-default login
gcloud projects describe "$TF_VAR_project_id"
terraform -chdir=bootstrap init
terraform -chdir=bootstrap plan -out=bootstrap.tfplan
```

Kiểm tra project và tên bucket trong plan. Nếu cần registry riêng, đặt `export TF_VAR_create_registry=true` **trước plan bootstrap** và giữ biến cho lần chạy sau. Chỉ tạo repository, không cấu hình CI, credential kéo image hay upload model.

## 3. Tạo tài nguyên thật — có thể phát sinh phí

Chỉ chạy khi chấp nhận chi phí. Kiểm tra trước khi dùng saved plan vì lệnh apply dưới đây không hỏi lại. Sao lưu bootstrap/terraform.tfstate ở nơi an toàn, không commit. Không khởi tạo lại bootstrap trên máy khác nếu chưa chuyển state.

```bash
terraform -chdir=bootstrap apply bootstrap.tfplan
gcloud compute regions describe "$TF_VAR_region" --project="$TF_VAR_project_id" --format='table(quotas.metric,quotas.usage,quotas.limit)' --flatten=quotas
gcloud compute project-info describe --project="$TF_VAR_project_id" --format='yaml(quotas)'
```

Mặc định cần còn đủ 8 vCPU, 2 VM, 2 IPv4 ngoài, 100 GB pd-balanced và quota mạng. Nếu thiếu, dừng hoặc đặt `export TF_VAR_machine_type=e2-standard-2` cho cả hai VM trước khi plan demo (tổng 4 vCPU; cần kiểm tra tải). Kiểm tra cả quota toàn project và zone còn capacity. Nếu đổi zone, đặt `TF_VAR_zone_suffix` trước khi tạo.

```bash
BUCKET=$(terraform -chdir=bootstrap output -raw state_bucket)
terraform -chdir=environments/demo init -reconfigure \
  -backend-config="bucket=$BUCKET" -backend-config="prefix=k3s/demo"
terraform -chdir=environments/demo plan -out=demo.tfplan
```

Đọc kỹ plan trước khi chạy tiếp. Đảm bảo đúng 2 VM, không xóa tài nguyên ngoài dự kiến.

```bash
terraform -chdir=environments/demo apply demo.tfplan
bash scripts/cluster.sh join
bash scripts/cluster.sh check
```

VM tạo xong chưa đồng nghĩa K3s sẵn sàng. Nếu SSH chưa lên hãy chờ rồi chạy lại join. Lần đầu gcloud có thể hỏi tạo SSH key. Server tạo bí mật riêng cho agent tại VM, không qua state. Lệnh join đọc token agent qua IAP và chuyển qua stdin cho agent. Không chạy với xtrace hay bật log HTTP. Kết quả mong đợi: hai node Ready, Metrics Server sẵn sàng, có số liệu của hai node. Nếu metrics chưa có mẫu, chạy lại check. Nếu startup lỗi, kiểm tra log trên VM:

```bash
gcloud compute ssh mlops-k3s-demo-server --project="$TF_VAR_project_id" --zone=asia-southeast1-a --tunnel-through-iap --command='sudo journalctl -u google-startup-scripts.service -n 80 --no-pager'
```

Đổi server thành agent hoặc zone nếu cần. Khi chỉ thay agent cùng tên, nếu gặp lỗi mật khẩu node cũ, kiểm tra VM cũ đã bị xóa và node cũ NotReady trước khi xóa đăng ký node cũ trên server rồi join lại.

## 4. Argo CD và truy cập tạm

```bash
bash scripts/cluster.sh argocd
bash scripts/cluster.sh connect
```

Giữ terminal này mở, ở terminal WSL khác chạy đúng lệnh export KUBECONFIG mà tunnel in ra. Kubeconfig tạm có quyền admin, không chia sẻ. Kiểm tra trước khi thao tác:

```bash
kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}'
kubectl get nodes
kubectl -n argocd get pods
kubectl -n argocd port-forward svc/argocd-server 8080:443
```

Endpoint phải là https://127.0.0.1:16443 và node tên mlops-k3s-demo-server/agent. Mở https://localhost:8080. Khi xong, Ctrl+C ở port-forward và tunnel, sau đó unset KUBECONFIG ở terminal phụ. Không gọi kubectl sau khi unset nếu chưa kiểm tra lại context.

Cụm đã triển khai dùng Application `mlops-sentiment-gcp` theo `deploy:k8s/overlays/gcp-harbor`, image từ Harbor nội bộ và truy cập quản trị qua Tailscale. Không apply manifest local hoặc bật Prune/Force/Self Heal hàng loạt. Xem [nghiệm thu và ALB](../../scripts/lifecycle/NGHIEM_THU_50K.md) trước khi thay đổi.

## 5. Dọn sau khi quay

Giữ nguyên biến project/region và backend đã init. Sao lưu DB, model, log, bằng chứng demo **trước**. K3s local-path và dữ liệu trên boot disk mất khi xóa/thay VM, kể cả thay startup script. Bucket model không tự sao lưu PVC.

```bash
terraform -chdir=environments/demo plan -destroy -out=destroy.tfplan
# Chỉ chạy sau khi xác nhận plan đúng cụm demo:
terraform -chdir=environments/demo apply destroy.tfplan
```

Không destroy bootstrap. Bucket và registry vẫn có thể tính phí lưu trữ; rà soát Billing, disk/IP còn lại và chính sách giữ phiên bản. Các API không bị tắt. Không commit tfvars, plan, credential, kubeconfig, state. Tên plan nên kết thúc bằng .tfplan để được Git bỏ qua.
