# Vòng đời Basic 50K trên GCP

Xem [cách tự test và kịch bản quay](DEMO_50K.md) và [CSV tổng hợp 6 câu](demo50.csv).

- `prepare.py` chạy **local**: kiểm tra hash nguồn, số hàng, ID trùng giữa train và validation; chỉ đóng gói ma trận thưa đã băm và mã nhãn. Coi cả ma trận là dữ liệu riêng tư. Không commit hoặc đưa vào image.
- `build50.py` dùng khi phát hành bộ 50K ban đầu. Không cần chạy lại cho mỗi lần retrain.
- Trên nhánh deploy, `k8s/overlays/gcp-harbor/trainer.py` dùng PVC riêng, đối chiếu v1 với MLflow, fit lại 50.000 + 100 mẫu tổng hợp và đánh giá trên 407 mẫu độc lập với train. Không tự gộp Live Predictions Log. Mỗi lần chạy tạo version mới, không cộng dồn hàng.
- `release.py` kiểm tra yêu cầu chờ; chỉ khi có `--execute` mới xử lý yêu cầu người vận hành đã duyệt. Workflow build candidate bằng `oci.py` và `candidate.py`. Sau khi Argo đồng bộ, operator kiểm tra phiên bản thực tế rồi mới đổi alias champion. Rollback dùng digest gốc. Chỉ Basic thay đổi.
- `drift.py` ghi snapshot Evidently từ phân phối nhãn dự đoán tổng hợp, không phải theo dõi trực tuyến.
- `live50.cjs` và `live-ui.cjs` là test có thao tác thật trên cụm demo qua port-forward loopback 18471. Dùng phiên xác thực qua stdin, không lưu token vào file/lệnh. Test phục vụ ghi các dự đoán tổng hợp; train/promote/rollback thay đổi trạng thái thật. Chỉ dùng khi đã có quyền và đúng cụm.

Test logic operator không cần cluster (từ thư mục này):

```bash
python3 -m unittest -v test_release
```

Không tự đặt lại alias, xóa bản ghi hay đưa dữ liệu cũ vào vòng chạy mới. Nếu phiên bản đang phục vụ không khớp đăng ký, dừng phát hành và đối chiếu MLflow, digest của Deployment, revision Argo và phản hồi /predict.
