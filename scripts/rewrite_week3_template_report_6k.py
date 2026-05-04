#!/usr/bin/env python3
"""Rewrite the week 3 template report so it only presents the 6k-stage story."""

from __future__ import annotations

import importlib.metadata
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont


PRESERVE_PARAGRAPHS = 16


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def weekly_dir(root: Path) -> Path:
    return root / "reports" / "weekly" / "tuan_3"


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def remove_paragraph(paragraph) -> None:
    p = paragraph._element
    p.getparent().remove(p)
    p._p = p._element = None


def remove_table(table) -> None:
    tbl = table._element
    tbl.getparent().remove(tbl)


def get_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for item in candidates:
        path = Path(item)
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def draw_table_image(output_path: Path, title: str, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> None:
    ensure_dir(output_path.parent)
    width = sum(col_widths) + 80
    row_height = 52
    height = 120 + row_height * (len(rows) + 1) + 40
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    title_font = get_font(28, bold=True)
    header_font = get_font(18, bold=True)
    cell_font = get_font(17, bold=False)

    draw.text((40, 22), title, fill="black", font=title_font)
    top = 80
    x = 40
    y = top
    draw.rectangle([x, y, width - 40, y + row_height], outline="black", width=2, fill="#e8eef7")
    current_x = x
    for header, col_width in zip(headers, col_widths):
        draw.line([current_x, y, current_x, y + row_height * (len(rows) + 1)], fill="black", width=2)
        draw.text((current_x + 10, y + 14), header, fill="black", font=header_font)
        current_x += col_width
    draw.line([width - 40, y, width - 40, y + row_height * (len(rows) + 1)], fill="black", width=2)

    for row_idx, row in enumerate(rows, start=1):
        row_top = y + row_height * row_idx
        draw.rectangle([x, row_top, width - 40, row_top + row_height], outline="black", width=1)
        current_x = x
        for cell, col_width in zip(row, col_widths):
            draw.text((current_x + 10, row_top + 14), str(cell), fill="black", font=cell_font)
            current_x += col_width

    image.save(output_path)


def add_heading_paragraph(doc: Document, text: str, style_name: str) -> None:
    p = doc.add_paragraph(style=style_name)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(13 if style_name == "Heading 2" else 14)
    run.bold = True


def add_normal_paragraph(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(13)


def add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(f"- {text}")
    run.font.name = "Times New Roman"
    run.font.size = Pt(13)


def add_figure(doc: Document, image_path: Path, caption: str) -> None:
    doc.add_picture(str(image_path), width=Inches(6.2))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    run.italic = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)


def build_images(out_dir: Path) -> tuple[Path, Path, Path, Path]:
    mlflow_version = importlib.metadata.version("mlflow")
    evidently_version = importlib.metadata.version("evidently")

    dataset_image = out_dir / "week3_dataset_progress_en.png"
    training_image = out_dir / "week3_training_summary_en.png"
    tools_image = out_dir / "week3_mlflow_evidently_setup_en.png"
    logging_image = out_dir / "week3_current_model_metrics_en.png"

    draw_table_image(
        dataset_image,
        "6k dataset summary",
        ["Stage", "Rows", "Note"],
        [
            ["Raw corpus", "6000", "MoMo + Grab reviews"],
            ["Train-ready set", "5951", "google_play_gold_v2"],
            ["Train split", "4761", "used for fitting"],
            ["Test split", "1190", "used for evaluation"],
        ],
        [220, 140, 320],
    )

    draw_table_image(
        training_image,
        "6k training summary",
        ["Task", "Selected model", "Accuracy", "Macro-F1", "Weighted-F1"],
        [
            ["sentiment", "TF-IDF + LR", "0.8773", "0.6431", "0.8863"],
            ["user_need", "TF-IDF + LinearSVM", "0.8655", "0.7484", "0.8645"],
        ],
        [150, 230, 130, 130, 150],
    )

    draw_table_image(
        tools_image,
        "MLflow and Evidently installation",
        ["Tool", "Version", "Install", "Local path", "Purpose"],
        [
            ["MLflow", mlflow_version, "pip install mlflow", "mlflow.db", "Track training runs"],
            ["Evidently", evidently_version, "pip install evidently", "evidently_workspace", "Monitor prediction output"],
        ],
        [120, 110, 220, 220, 210],
    )

    draw_table_image(
        logging_image,
        "6k logging targets and metrics",
        ["Task", "MLflow experiment", "Evidently project", "Accuracy", "Macro-F1"],
        [
            ["sentiment", "momo-week3-demo-6k", "week3-demo-sentiment", "0.8773", "0.6431"],
            ["user_need", "momo-week3-demo-6k", "week3-demo-user_need", "0.8655", "0.7484"],
        ],
        [130, 250, 240, 120, 120],
    )

    return dataset_image, training_image, tools_image, logging_image


def rewrite_docx(doc_path: Path, dataset_image: Path, training_image: Path, tools_image: Path, logging_image: Path) -> None:
    doc = Document(doc_path)

    while len(doc.paragraphs) > PRESERVE_PARAGRAPHS:
        remove_paragraph(doc.paragraphs[PRESERVE_PARAGRAPHS])
    while doc.tables:
        remove_table(doc.tables[0])

    add_heading_paragraph(doc, "1.THÔNG TIN CHUNG", "Heading 1")
    add_normal_paragraph(
        doc,
        "Trong tuần 3, nhóm tập trung vào việc chuẩn bị bộ dữ liệu thật khoảng 6.000 dòng, huấn luyện baseline ban đầu và cài đặt thêm các công cụ hỗ trợ theo dõi thí nghiệm trong quá trình train mô hình."
    )
    add_heading_paragraph(doc, "1.1 Tên đề tài", "Heading 2")
    add_normal_paragraph(
        doc,
        "Xây dựng nền tảng MLOps End-to-End tự động hóa luồng triển khai mô hình học máy với kiến trúc GitOps và Cloud-Native trên Kubernetes."
    )
    add_heading_paragraph(doc, "1.2 Phạm vi công việc tuần 3", "Heading 2")
    add_bullet(doc, "Chuẩn bị bộ dữ liệu thật 6.000 review từ Google Play.")
    add_bullet(doc, "Huấn luyện baseline TF-IDF + Logistic Regression và TF-IDF + LinearSVM.")
    add_bullet(doc, "Cài đặt MLflow và Evidently để hỗ trợ giám sát model trong lúc train.")
    add_bullet(doc, "Log kết quả của mô hình 6k để phục vụ minh họa giao diện trong báo cáo.")

    add_heading_paragraph(doc, "2. NỘI DUNG THỰC HIỆN", "Heading 1")
    add_heading_paragraph(doc, "2.1 Chuẩn bị bộ dữ liệu thật 6.000 dòng", "Heading 2")
    add_normal_paragraph(
        doc,
        "Trong tuần 3, nhóm chuẩn bị một bộ dữ liệu thật gồm khoảng 6.000 review từ Google Play. Ở giai đoạn này, dữ liệu chủ yếu được lấy từ hai ứng dụng là MoMo và Grab để nhóm có thể nhanh chóng xây dựng pipeline train và đánh giá baseline ban đầu."
    )
    add_normal_paragraph(
        doc,
        "Sau bước thu thập và làm sạch dữ liệu, nhóm tạo bộ train-ready tương ứng checkpoint google_play_gold_v2. Mốc dữ liệu này phù hợp để nhóm kiểm tra nhanh chất lượng pipeline và lấy kết quả minh họa cho phần báo cáo tuần 3."
    )
    add_heading_paragraph(doc, "2.2 Huấn luyện baseline trên bộ dữ liệu 6k", "Heading 2")
    add_normal_paragraph(
        doc,
        "Trên bộ dữ liệu 6k, nhóm huấn luyện hai baseline chính là TF-IDF + Logistic Regression và TF-IDF + LinearSVM. Hai mô hình này được benchmark riêng theo hai tác vụ sentiment và user_need để chọn ra cấu hình phù hợp nhất cho từng tác vụ."
    )
    add_normal_paragraph(
        doc,
        "Kết quả benchmark ở mốc này được dùng như checkpoint đầu tiên để nhóm theo dõi trên giao diện MLflow và Evidently trước khi mở rộng dữ liệu ở các tuần tiếp theo."
    )
    add_heading_paragraph(doc, "2.3 Cài đặt MLflow và Evidently", "Heading 2")
    add_normal_paragraph(
        doc,
        "Trong tuần 3, nhóm cài đặt thêm MLflow và Evidently trong môi trường .mlops-venv. Hai công cụ này được dùng để hỗ trợ theo dõi trong lúc train mô hình, lưu thông số, và kiểm tra kết quả đầu ra của model."
    )
    add_normal_paragraph(
        doc,
        "Về cách cài đặt, nhóm sử dụng pip install mlflow và pip install evidently, sau đó cấu hình MLflow với local tracking database mlflow.db và cấu hình Evidently với workspace cục bộ tại evidently_workspace."
    )
    add_heading_paragraph(doc, "2.4 Log mô hình 6k lên giao diện theo dõi", "Heading 2")
    add_normal_paragraph(
        doc,
        "Sau khi huấn luyện xong checkpoint 6k, nhóm log mô hình sentiment và user_need lên MLflow để lưu các metric chính như accuracy, macro-F1 và weighted-F1. Đồng thời, nhóm đẩy prediction output sang Evidently để có thể theo dõi dữ liệu dự đoán và chụp giao diện minh họa trong báo cáo."
    )
    add_figure(doc, tools_image, "Figure 1. MLflow and Evidently installation summary.")

    add_heading_paragraph(doc, "3. KẾT QUẢ ĐẠT ĐƯỢC", "Heading 1")
    add_heading_paragraph(doc, "3.1 Kết quả về dữ liệu", "Heading 2")
    add_normal_paragraph(
        doc,
        "Ở thời điểm báo cáo tuần 3, nhóm đang sử dụng bộ dữ liệu thật khoảng 6.000 review để huấn luyện và đánh giá baseline. Từ bộ dữ liệu này, nhóm tạo ra bộ train-ready cho checkpoint google_play_gold_v2 với 4.761 dòng train và 1.190 dòng test."
    )
    add_normal_paragraph(
        doc,
        "Mốc dữ liệu 6k này đủ để nhóm đánh giá sơ bộ hai tác vụ sentiment và user_need, đồng thời dùng làm checkpoint đầu tiên để minh họa cách theo dõi mô hình trên MLflow và Evidently."
    )
    add_figure(doc, dataset_image, "Figure 2. 6k dataset summary.")

    add_heading_paragraph(doc, "3.2 Kết quả train model 6k", "Heading 2")
    add_normal_paragraph(
        doc,
        "Kết quả train trên bộ dữ liệu 6k cho thấy mỗi tác vụ có một baseline phù hợp hơn. Với sentiment, TF-IDF + Logistic Regression cho kết quả tốt hơn về macro-F1. Với user_need, TF-IDF + LinearSVM cho kết quả tốt hơn và ổn định hơn."
    )
    add_normal_paragraph(
        doc,
        "Cụ thể, sentiment đạt accuracy 0.8773 và macro-F1 0.6431. Trong khi đó, user_need đạt accuracy 0.8655 và macro-F1 0.7484. Các kết quả này được nhóm dùng làm mốc ban đầu để hiển thị trên giao diện theo dõi."
    )
    add_figure(doc, training_image, "Figure 3. 6k training summary.")

    add_heading_paragraph(doc, "3.3 Thông số model 6k đã log lên MLflow và Evidently", "Heading 2")
    add_normal_paragraph(
        doc,
        "Checkpoint được log lên giao diện theo dõi là google_play_gold_v2. Trong MLflow, nhóm lưu các metric chính của hai model đã chọn. Trong Evidently, nhóm lưu prediction output tương ứng để kiểm tra nhanh kết quả phân loại và dữ liệu đầu ra."
    )
    add_normal_paragraph(
        doc,
        "Phần này chỉ nhằm phục vụ theo dõi mô hình trong lúc train và minh họa giao diện, chưa phải là mốc cuối cùng của hệ thống. Ở các tuần tiếp theo, nhóm sẽ tiếp tục mở rộng dữ liệu và cập nhật lại bản model tốt hơn."
    )
    add_figure(doc, logging_image, "Figure 4. 6k logged model summary.")

    add_heading_paragraph(doc, "3.4 Nhận xét ngắn gọn", "Heading 2")
    add_bullet(doc, "Bộ dữ liệu 6k đủ để nhóm xây dựng baseline và kiểm tra pipeline huấn luyện.")
    add_bullet(doc, "TF-IDF + Logistic Regression phù hợp hơn cho sentiment ở mốc hiện tại.")
    add_bullet(doc, "TF-IDF + LinearSVM phù hợp hơn cho user_need ở mốc hiện tại.")
    add_bullet(doc, "MLflow và Evidently đã được tích hợp ở mức cơ bản để giám sát model trong lúc train.")

    add_heading_paragraph(doc, "4. HƯỚNG ĐI TIẾP THEO", "Heading 1")
    add_heading_paragraph(doc, "4.1 Hướng triển khai gần nhất", "Heading 2")
    add_normal_paragraph(
        doc,
        "Trong giai đoạn gần nhất, nhóm sẽ tiếp tục dùng checkpoint 6k để hoàn thiện phần minh họa giao diện và mô tả quy trình giám sát mô hình trong báo cáo."
    )
    add_heading_paragraph(doc, "4.2 Công việc dự kiến tiếp theo", "Heading 2")
    add_bullet(doc, "Mở rộng thêm dữ liệu ở các tuần tiếp theo để nâng chất lượng mô hình.")
    add_bullet(doc, "Kết nối chặt hơn phần train với phần deploy và monitoring.")
    add_bullet(doc, "Tiếp tục hoàn thiện báo cáo chính của đồ án khi có thêm checkpoint mới.")

    add_heading_paragraph(doc, "NGUỒN THAM KHẢO", "Heading 1")
    add_bullet(doc, "Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. https://arxiv.org/abs/1810.04805")
    add_bullet(doc, "Dat Quoc Nguyen, Anh Tuan Nguyen. PhoBERT: Pre-trained language models for Vietnamese. https://aclanthology.org/2020.findings-emnlp.92/")
    add_bullet(doc, "Minh-Thang Luong Nguyen et al. VnCoreNLP: A Vietnamese Natural Language Processing Toolkit. https://arxiv.org/abs/1801.01331")
    add_bullet(doc, "MLflow Documentation. https://mlflow.org/docs/latest/index.html")
    add_bullet(doc, "Evidently Documentation. https://docs.evidentlyai.com/")
    add_bullet(doc, "Bao cao benchmark noi bo: reports/benchmarks/google_play_gold_v2/comparison.md")
    add_bullet(doc, "Bao cao metric noi bo: reports/benchmarks/google_play_gold_v2/lr/sentiment_metrics.json va reports/benchmarks/google_play_gold_v2/svm/user_need_metrics.json")

    doc.save(doc_path)


def main() -> None:
    root = project_root()
    out_dir = weekly_dir(root)
    ensure_dir(out_dir)

    dataset_image, training_image, tools_image, logging_image = build_images(out_dir)
    rewrite_docx(out_dir / "Content (2).docx", dataset_image, training_image, tools_image, logging_image)

    print(f"Updated docx: {out_dir / 'Content (2).docx'}")
    print(f"Dataset image: {dataset_image}")
    print(f"Training image: {training_image}")
    print(f"Tools image: {tools_image}")
    print(f"Logging image: {logging_image}")


if __name__ == "__main__":
    main()
