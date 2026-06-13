"""Sinh ProcessReport-Week8.docx theo format giống Week 7.

Chạy:
    .mlops-venv/bin/python scripts/generate_processreport_week8.py
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = Path("ProcessReport/ProcessReport-Week8.docx")


def add_heading(doc: Document, text: str, *, bold=True, size=12, align=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    return p


def add_para(doc: Document, text: str, *, bold=False, italic=False, size=12, align=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    return p


def add_image_placeholder(doc: Document, title: str, instruction: str, expected: str):
    """Tạo placeholder cho ảnh: tiêu đề in đậm + caption, người dùng tự import ảnh vào."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"[ẢNH] {title}")
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0xC0, 0x50, 0x4D)

    # Hướng dẫn chụp (italic, nhỏ hơn)
    p2 = doc.add_paragraph()
    r2 = p2.add_run(f"   Cách chụp: {instruction}")
    r2.italic = True
    r2.font.size = Pt(10)
    r2.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

    # Kết quả mong đợi
    p3 = doc.add_paragraph()
    r3 = p3.add_run(f"   Kết quả mong đợi: {expected}")
    r3.italic = True
    r3.font.size = Pt(10)
    r3.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

    # Khoảng trống để chèn ảnh
    doc.add_paragraph()


def main() -> None:
    doc = Document()

    # ====== HEADER ======
    add_para(doc, "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN, ĐHQG-HCM",
             bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "KHOA MẠNG MÁY TÍNH VÀ TRUYỀN THÔNG",
             bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "BÁO CÁO TIẾN ĐỘ ĐỒ ÁN CHUYÊN NGÀNH TUẦN 8",
             bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "")

    add_para(doc, "ĐỀ TÀI: Xây dựng nền tảng MLOps dựa trên mô hình GitOps cho các "
                  "ứng dụng Microservices trên Kubernetes", bold=True)
    add_para(doc, "Môn học: NT114.Q21 – Đồ án chuyên ngành")
    add_para(doc, "Giảng viên hướng dẫn: Lê Anh Tuấn")
    add_para(doc, "Thành viên, bao gồm: ")
    add_para(doc, "\tCao Cao Nguyên Trình\t23521659\t\tChủ nhiệm đề tài")
    add_para(doc, "\tNguyễn Xuân Hiếu\t           23520489\t\tThành viên")
    add_para(doc, "Thời gian thực hiện: 28/4/2026 - 4/5/2026")
    add_para(doc, "")

    # ====== 1. Tóm tắt ======
    add_heading(doc, "1. Tóm tắt & Mục tiêu Tuần 8", size=13)
    add_para(doc,
        "Tuần 8 tập trung vào việc thay thế dịch vụ MLflow trên DagsHub bằng một "
        "MLflow Tracking Server tự dựng (self-hosted) chạy trên cụm Kubernetes. "
        "Hệ thống được tách thành ba thành phần riêng biệt nhằm chủ động quản lý "
        "dữ liệu thí nghiệm và tạo bước đệm sang AWS S3 thật ở Tuần 9: "
        "(1) MySQL 8 lưu trữ siêu dữ liệu run/experiment/metrics/params/tags; "
        "(2) MinIO (S3-compatible) lưu trữ artifact (model file, plot, log); "
        "(3) MLflow Tracking Server đóng gói trong image custom giao tiếp với "
        "hai backend trên qua biến môi trường. Cuối tuần đã verify thành công "
        "vòng đời end-to-end: log run từ Python client, ghi metrics vào MySQL, "
        "đẩy artifact lên MinIO, model-service trong namespace mlops-sentiment "
        "kéo được model qua MLflow Registry.")
    add_para(doc, "")

    # ====== 2. Chi tiết công việc ======
    add_heading(doc, "2. Chi tiết công việc thực hiện", size=13)
    add_para(doc, "")

    # 2.1 MySQL
    add_heading(doc, "2.1. Triển khai MySQL backend store cho MLflow")
    add_para(doc,
        "Mục tiêu của MySQL trong stack MLflow là lưu trữ siêu dữ liệu thí nghiệm "
        "(experiment, run, metrics, params, tags). Thành phần này được triển khai "
        "dưới dạng StatefulSet với PersistentVolumeClaim 5Gi để dữ liệu duy trì qua "
        "rolling-update và restart pod. Các giá trị xác thực không hard-code trong "
        "manifest mà được tạo bằng kubectl create secret từ chuỗi sinh bằng OpenSSL.")
    add_para(doc, "Cấu hình chính trong k8s/mlflow/mysql.yaml:", italic=True)
    add_para(doc, "- StatefulSet 1 replica, image mysql:8.0")
    add_para(doc, "- volumeClaimTemplates: 5Gi accessModes ReadWriteOnce")
    add_para(doc, "- Service headless (clusterIP: None) tên mysql trong namespace mlflow")
    add_para(doc, "- Secret mysql-credentials chứa MYSQL_ROOT_PASSWORD, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE")
    add_para(doc, "- args: --default-authentication-plugin=caching_sha2_password để tương thích pymysql")
    add_para(doc, "- readinessProbe: mysqladmin ping mỗi 10s")
    add_para(doc, "")

    add_image_placeholder(doc,
        "Hình 2.1.a: Pod MySQL Running và PVC đã Bound",
        "kubectl --context k3d-mlops-week7 -n mlflow get pods,pvc -l app=mysql; "
        "chụp toàn bộ output terminal.",
        "Pod mysql-0 ở trạng thái 1/1 Running; PVC data-mysql-0 ở trạng thái Bound, capacity 5Gi.")

    add_image_placeholder(doc,
        "Hình 2.1.b: Schema MLflow trong MySQL (sau khi MLflow Server upgrade DB)",
        "kubectl --context k3d-mlops-week7 -n mlflow exec mysql-0 -- "
        "sh -c 'mysql -uroot -p\"$MYSQL_ROOT_PASSWORD\" mlflow -e \"SHOW TABLES;\"'",
        "Liệt kê khoảng 15-20 bảng: experiments, runs, metrics, params, tags, "
        "registered_models, model_versions… chứng minh MLflow đã tự upgrade schema.")

    # 2.2 MinIO
    add_heading(doc, "2.2. Triển khai MinIO làm artifact store (S3-compatible)")
    add_para(doc,
        "MinIO được lựa chọn vì cung cấp API tương thích S3 100%, cho phép sử "
        "dụng trực tiếp boto3 trong Python client mà không cần đổi code khi sang "
        "AWS S3 ở Tuần 9. Thành phần gồm Deployment với PVC 20Gi cho data, hai "
        "cổng dịch vụ (9000 cho S3 API, 9001 cho Console UI) và một Job init "
        "dùng MinIO Client (mc) tự động tạo bucket mlflow-artifacts ngay khi "
        "MinIO sẵn sàng.")
    add_para(doc, "Cấu hình chính trong k8s/mlflow/minio.yaml:", italic=True)
    add_para(doc, "- Deployment minio replicas=1, strategy Recreate (PVC RWO)")
    add_para(doc, "- PVC minio-data 20Gi RWO")
    add_para(doc, "- Service NodePort: 9000:30900 (S3 API), 9001:30901 (Console)")
    add_para(doc, "- Secret minio-credentials chứa AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY")
    add_para(doc, "- Job minio-mc-init dùng image minio/mc, retry tới khi MinIO ready rồi mc mb tạo bucket")
    add_para(doc, "")

    add_image_placeholder(doc,
        "Hình 2.2.a: Pod MinIO Running và Job init đã Completed",
        "kubectl --context k3d-mlops-week7 -n mlflow get pods,job,pvc -l app=minio "
        "hoặc kubectl get pods -n mlflow",
        "Pod minio-xxxxx ở trạng thái 1/1 Running; Job minio-mc-init ở trạng thái "
        "Completed (1/1); PVC minio-data Bound 20Gi.")

    add_image_placeholder(doc,
        "Hình 2.2.b: Bucket mlflow-artifacts đã được tạo trên MinIO Console",
        "Mở http://localhost:30901, login mlflowS3User / minioStrongPwd!2026, "
        "vào tab Object Browser. Chụp danh sách bucket.",
        "Hiển thị bucket mlflow-artifacts với dung lượng/object count tương ứng số "
        "run đã log (vd: 4 objects sau 4 run thử nghiệm).")

    # 2.3 MLflow Server
    add_heading(doc, "2.3. Triển khai MLflow Tracking Server")
    add_para(doc,
        "MLflow Tracking Server được đóng gói trong image custom "
        "spotify/mlflow-server:dev (built và push lên Harbor) bao gồm "
        "mlflow 2.17.2, pymysql để giao tiếp MySQL và boto3 để giao tiếp MinIO/S3. "
        "Deployment có một initContainer chờ MySQL ready trước khi MLflow tự động "
        "thực hiện schema upgrade — tránh CrashLoopBackOff khi rolling deploy. "
        "Tracking Server đọc cấu hình từ biến môi trường: BACKEND_STORE_URI trỏ "
        "tới MySQL, DEFAULT_ARTIFACT_ROOT trỏ tới s3://mlflow-artifacts/, và "
        "MLFLOW_S3_ENDPOINT_URL trỏ về MinIO trong cụm.")
    add_para(doc, "Cấu hình chính trong k8s/mlflow/mlflow.yaml:", italic=True)
    add_para(doc, "- initContainer wait-mysql: until mysqladmin ping; do sleep 3; done")
    add_para(doc, "- container mlflow:")
    add_para(doc, "    image 172.31.130.58:8083/mlops/mlflow-server:dev")
    add_para(doc, "    BACKEND_STORE_URI: mysql+pymysql://mlflow:$(MYSQL_PASSWORD)@mysql.mlflow.svc:3306/mlflow")
    add_para(doc, "    DEFAULT_ARTIFACT_ROOT: s3://mlflow-artifacts/")
    add_para(doc, "    MLFLOW_S3_ENDPOINT_URL: http://minio.mlflow.svc:9000")
    add_para(doc, "    envFrom: mysql-credentials, minio-credentials")
    add_para(doc, "- Service NodePort 5000:30500")
    add_para(doc, "- readinessProbe httpGet /health port 5000, initialDelay 30s")
    add_para(doc, "")

    add_image_placeholder(doc,
        "Hình 2.3.a: Cả 3 thành phần stack MLflow đều Running",
        "kubectl --context k3d-mlops-week7 -n mlflow get pods,svc,pvc",
        "Pod mysql-0, minio-xxxxx, mlflow-xxxxx đều 1/1 Running; "
        "3 Service (mysql ClusterIP None, minio + mlflow NodePort); "
        "2 PVC Bound (5Gi MySQL, 20Gi MinIO).")

    add_image_placeholder(doc,
        "Hình 2.3.b: Giao diện MLflow Tracking Server",
        "Mở http://localhost:30500 (qua NodePort) hoặc http://mlflow.spotify-mlops.local "
        "(qua Ingress). Chụp trang Experiments hiển thị danh sách thí nghiệm.",
        "Hiển thị các experiment: Default, week8-bootstrap, spotify-sentiment "
        "với artifact_location bắt đầu bằng s3://mlflow-artifacts/.")

    # 2.4 Smoke test
    add_heading(doc, "2.4. Smoke test end-to-end và register baseline model")
    add_para(doc,
        "Quy trình verify được thực hiện theo hai bước. Bước thứ nhất chạy một pod "
        "Python tạm thời trong cụm để log một run thử nghiệm gồm hai metric "
        "(accuracy=0.92, f1=0.91), một param (algo=tfidf+lr) và một text artifact "
        "(note.txt). Sau khi run kết thúc, dữ liệu được kiểm chứng bằng cách query "
        "trực tiếp MySQL (thấy bản ghi trong bảng metrics, params) và liệt kê đối "
        "tượng trên MinIO bằng MinIO Client (thấy file note.txt trong bucket "
        "mlflow-artifacts/<exp_id>/<run_id>/artifacts/). "
        "Bước thứ hai import baseline đã promote ở Tuần 4 vào MLflow Model "
        "Registry, đặt tên spotify-sentiment, sau đó promote phiên bản 1 sang "
        "stage Production để model-service tự động pull về khi rolling restart.")
    add_para(doc, "")

    add_image_placeholder(doc,
        "Hình 2.4.a: Log run smoke test thành công",
        "kubectl --context k3d-mlops-week7 -n mlflow logs mlflow-test "
        "(sau khi đã run pod test với mlflow.log_metric + mlflow.log_text)",
        "Output có dòng 'OK run_id= xxx artifact_uri= s3://mlflow-artifacts/...' và "
        "URL run trong MLflow UI.")

    add_image_placeholder(doc,
        "Hình 2.4.b: Metrics và params trong MySQL",
        "kubectl --context k3d-mlops-week7 -n mlflow exec mysql-0 -- "
        "sh -c 'mysql -uroot -p\"$MYSQL_ROOT_PASSWORD\" mlflow -e "
        "\"SELECT run_uuid, \\`key\\`, value FROM metrics; "
        "SELECT run_uuid, \\`key\\`, value FROM params;\"'",
        "Hiển thị bản ghi accuracy=0.92, f1=0.91 trong bảng metrics, "
        "algo=tfidf+lr trong bảng params.")

    add_image_placeholder(doc,
        "Hình 2.4.c: Artifact trong bucket MinIO",
        "kubectl --context k3d-mlops-week7 -n mlflow exec deploy/minio -- "
        "sh -c 'mc alias set local http://localhost:9000 $MINIO_ROOT_USER "
        "$MINIO_ROOT_PASSWORD; mc ls -r local/mlflow-artifacts/'",
        "Liệt kê file note.txt và các thư mục model/ với MLmodel, conda.yaml, "
        "model.pkl tương ứng các run đã log.")

    add_image_placeholder(doc,
        "Hình 2.4.d: Model Registry trang Models trên MLflow UI",
        "Mở http://localhost:30500/#/models, click vào spotify-sentiment.",
        "Hiển thị model spotify-sentiment với Version 1 ở stage Production, "
        "cột source trỏ về run import-baseline-v1.")

    # 2.5 Tích hợp app
    add_heading(doc, "2.5. Tích hợp với model-service và DAG huấn luyện")
    add_para(doc,
        "Thay đổi tích hợp trong Tuần 8 gồm: cập nhật biến môi trường "
        "MLFLOW_TRACKING_URI trong model/server.py, model/train.py và "
        "airflow/dags/spotify_train_dag.py từ DagsHub sang địa chỉ DNS trong cụm "
        "(http://mlflow.mlflow.svc:5000); đổi tên Secret tham chiếu trong manifest "
        "k8s/spotify-app.yaml từ mlflow-credentials sang mlflow-s3-credentials; "
        "thêm hai biến MLFLOW_S3_ENDPOINT_URL và AWS_DEFAULT_REGION vào block env. "
        "Secret này được sao chép từ namespace mlflow sang namespace mlops-sentiment "
        "bằng kubectl get + sed để cùng giá trị, đảm bảo model-service xác thực "
        "đúng với MinIO khi MLflow trả về URL artifact dạng s3://.")
    add_para(doc, "")

    add_image_placeholder(doc,
        "Hình 2.5.a: Secret mlflow-s3-credentials đã clone sang ns mlops-sentiment",
        "kubectl --context k3d-mlops-week7 -n mlops-sentiment get secret "
        "mlflow-s3-credentials -o jsonpath='{.data}' | python3 -m json.tool",
        "Hiển thị 2 key AWS_ACCESS_KEY_ID và AWS_SECRET_ACCESS_KEY (giá trị base64).")

    add_image_placeholder(doc,
        "Hình 2.5.b: Biến môi trường MLflow của pod model-service",
        "kubectl --context k3d-mlops-week7 -n mlops-sentiment exec "
        "deploy/model-service -- env | grep -E 'MLFLOW|AWS' | sort",
        "Liệt kê: MLFLOW_TRACKING_URI=http://mlflow.mlflow.svc:5000, "
        "MLFLOW_MODEL_NAME=spotify-sentiment, MLFLOW_MODEL_STAGE=Production, "
        "MLFLOW_S3_ENDPOINT_URL=http://minio.mlflow.svc:9000, AWS_DEFAULT_REGION, "
        "AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY.")

    add_image_placeholder(doc,
        "Hình 2.5.c: Health check model-service báo model_loaded=true",
        "curl -s -H \"Host: spotify-mlops.local\" "
        "http://localhost:8088/model/health | python3 -m json.tool",
        "Output: {\"status\":\"ok\", \"model_loaded\": true} — chứng minh "
        "model-service đã pull thành công model spotify-sentiment Production "
        "từ MLflow Registry.")

    # ====== 3. Kết quả + kế hoạch ======
    add_heading(doc, "3. Kết quả đạt được và kế hoạch tuần", size=13)
    add_para(doc, "Kết quả đạt được:", bold=True)
    add_para(doc,
        "- Triển khai thành công ba thành phần MLflow self-hosted (MySQL, MinIO, "
        "MLflow Server) trong namespace mlflow trên cụm Kubernetes, dùng PVC "
        "5Gi và 20Gi để giữ dữ liệu qua restart.")
    add_para(doc,
        "- Tách rõ hai loại lưu trữ: MySQL cho siêu dữ liệu (truy vấn nhanh, "
        "ACID) và MinIO cho artifact (blob lớn, API S3) — kiến trúc khớp với "
        "best-practice MLflow trong production.")
    add_para(doc,
        "- Đóng gói MLflow Tracking Server thành Docker image custom, push lên "
        "Harbor registry, kết nối qua DNS service nội bộ cụm, không phụ thuộc "
        "DagsHub bên ngoài.")
    add_para(doc,
        "- Smoke test end-to-end thành công: log run → metrics ghi vào MySQL → "
        "artifact đẩy lên MinIO → model spotify-sentiment đăng ký vào Registry "
        "ở stage Production → model-service pull được model qua URL s3:// và "
        "trả model_loaded=true.")
    add_para(doc,
        "- Toàn bộ stack mới được tích hợp vào pipeline GitOps: ArgoCD "
        "Application spotify-mlops mở rộng directory.include để watch thêm thư "
        "mục k8s/mlflow/, các thay đổi manifest tự động sync lên cụm.")

    add_para(doc, "Kế hoạch Tuần 9:", bold=True)
    add_para(doc,
        "1. Triển khai stack giám sát Evidently AI gồm collector "
        "(evidently-service nhận event /iterate từ backend) và dashboard "
        "(evidently-ui hiển thị Data Drift report) trong cùng namespace "
        "mlops-sentiment.")
    add_para(doc,
        "2. Build reference dataset từ tập gold v5 đã có sẵn ở Tuần 3, upload "
        "vào PVC chia sẻ giữa hai pod để collector có cơ sở so sánh data "
        "drift mỗi khi flush snapshot.")
    add_para(doc,
        "3. Khảo sát phương án migrate artifact store từ MinIO local sang AWS "
        "S3 thật khi có credentials — chỉ cần đổi DEFAULT_ARTIFACT_ROOT và bỏ "
        "MLFLOW_S3_ENDPOINT_URL, không sửa code Python.")
    add_para(doc, "")

    # ====== Reference ======
    add_heading(doc, "NGUỒN THAM KHẢO", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_para(doc, "[1] MLflow Documentation – https://mlflow.org/docs/latest/index.html")
    add_para(doc, "[2] MinIO Object Storage – https://min.io/docs/minio/kubernetes/upstream/")
    add_para(doc, "[3] MySQL StatefulSet trên Kubernetes – https://kubernetes.io/docs/tasks/run-application/run-replicated-stateful-application/")
    add_para(doc, "[4] Boto3 S3 Client – https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html")
    add_para(doc, "[5] ArgoCD Multi-source Application – https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"✓ Đã tạo: {OUT}")
    print(f"  Kích thước: {OUT.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
