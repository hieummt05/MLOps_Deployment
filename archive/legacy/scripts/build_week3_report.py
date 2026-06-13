#!/usr/bin/env python3
"""Build week 3 report docx and summary figures."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from PIL import Image, ImageDraw, ImageFont


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def reports_dir(root: Path) -> Path:
    return root / "reports" / "weekly" / "tuan_3"


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def read_dataset_len(path: Path) -> int:
    with path.open(encoding="utf-8", newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def parse_benchmark_report(path: Path) -> dict[str, dict[str, dict[str, str]]]:
    text = path.read_text(encoding="utf-8")
    results: dict[str, dict[str, dict[str, str]]] = {}
    current_task = None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("## Task:"):
            match = re.search(r"`([^`]+)`", line)
            current_task = match.group(1) if match else None
            results[current_task] = {}
            i += 3
            while i < len(lines):
                row = lines[i].strip()
                if not row.startswith("|"):
                    break
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                if len(cells) >= 6:
                    model = cells[0].replace("`", "")
                    results[current_task][model] = {
                        "status": cells[1].replace("`", ""),
                        "accuracy": cells[2],
                        "macro_f1": cells[3],
                        "weighted_f1": cells[4],
                        "note": cells[5].replace("`", ""),
                    }
                i += 1
            continue
        i += 1
    return results


def parse_finalization_report(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    patterns = {
        "drop": r"So dong bi drop: `(\d+)`",
        "manual_keep": r"So dong manual keep: `(\d+)`",
        "auto_keep": r"So dong auto keep: `(\d+)`",
        "needs_review": r"So dong chua review xong: `(\d+)`",
    }
    result = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        result[key] = match.group(1) if match else ""
    return result


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        font_path = Path(path)
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size)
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

    draw.text((40, 24), title, fill="black", font=title_font)
    top = 80
    x = 40
    y = top

    # Header
    draw.rectangle([x, y, width - 40, y + row_height], outline="black", width=2, fill="#e8eef7")
    current_x = x
    for header, col_width in zip(headers, col_widths):
        draw.line([current_x, y, current_x, y + row_height * (len(rows) + 1)], fill="black", width=2)
        draw.text((current_x + 10, y + 14), header, fill="black", font=header_font)
        current_x += col_width
    draw.line([width - 40, y, width - 40, y + row_height * (len(rows) + 1)], fill="black", width=2)

    # Rows
    for row_idx, row in enumerate(rows, start=1):
        row_top = y + row_height * row_idx
        draw.rectangle([x, row_top, width - 40, row_top + row_height], outline="black", width=1)
        current_x = x
        for cell, col_width in zip(row, col_widths):
            draw.text((current_x + 10, row_top + 14), str(cell), fill="black", font=cell_font)
            current_x += col_width

    image.save(output_path)


def set_normal_style(document: Document) -> None:
    style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.font.size = Pt(13)


def set_heading_text(paragraph, text: str, bold: bool = True, size: int = 14, align=WD_ALIGN_PARAGRAPH.LEFT) -> None:
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    paragraph.alignment = align


def add_page_number(section) -> None:
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_char1, instr_text, fld_char2])


def build_docx(
    output_path: Path,
    metrics_image: Path,
    progress_image: Path,
    benchmark_v3: dict,
    benchmark_v5: dict,
    stats_v5: dict[str, str],
) -> None:
    ensure_dir(output_path.parent)
    doc = Document()
    set_normal_style(doc)
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    add_page_number(section)

    p = doc.add_paragraph()
    set_heading_text(p, "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN, ĐHQG-HCM", size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    set_heading_text(p, "KHOA MẠNG MÁY TÍNH VÀ TRUYỀN THÔNG", size=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    set_heading_text(p, "BÁO CÁO NỘI DUNG THỰC HIỆN ĐỒ ÁN CHUYÊN NGÀNH", size=15, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    set_heading_text(p, "BÁO CÁO TUẦN 3", size=16, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    set_heading_text(p, "Môn học: NT114.Q21 - Đồ án chuyên ngành", size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    set_heading_text(p, "Giảng viên hướng dẫn: Lê Anh Tuấn", size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    set_heading_text(p, "Thực hiện bởi nhóm:", size=13, align=WD_ALIGN_PARAGRAPH.CENTER)

    table = doc.add_table(rows=3, cols=3)
    table.style = "Table Grid"
    table.cell(0, 0).text = "Họ và tên"
    table.cell(0, 1).text = "MSSV"
    table.cell(0, 2).text = "Vai trò"
    table.cell(1, 0).text = "Cao Cao Nguyên Trình"
    table.cell(1, 1).text = "23521659"
    table.cell(1, 2).text = "Trưởng nhóm"
    table.cell(2, 0).text = "Nguyễn Xuân Hiếu"
    table.cell(2, 1).text = "23520489"
    table.cell(2, 2).text = "Thành viên"

    p = doc.add_paragraph()
    set_heading_text(p, "Thời gian cập nhật: đến ngày 29/03/2026", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)

    doc.add_page_break()

    doc.add_heading("1. THÔNG TIN CHUNG", level=1)
    doc.add_heading("1.1 Tên đề tài", level=2)
    doc.add_paragraph(
        "Xây dựng nền tảng MLOps End-to-End tự động hóa luồng triển khai mô hình học máy với kiến trúc GitOps và Cloud-Native trên Kubernetes."
    )
    doc.add_heading("1.2 Mục tiêu công việc trong tuần 3", level=2)
    doc.add_paragraph(
        "Trong tuần 3, nhóm tập trung vào ba mục tiêu chính: mở rộng bộ dữ liệu thật từ Google Play, tổ chức quy trình review ưu tiên để tăng chất lượng nhãn, và huấn luyện lại nhiều phiên bản mô hình để đánh giá tác động của dữ liệu mới lên hai tác vụ sentiment và user_need."
    )

    doc.add_heading("2. NỘI DUNG THỰC HIỆN", level=1)
    doc.add_heading("2.1 Mở rộng dữ liệu thật từ Google Play", level=2)
    doc.add_paragraph(
        "Nhóm đã mở rộng corpus từ 6.000 review thật lên 16.000 review thật bằng cách bổ sung dữ liệu từ 4 ứng dụng mới gồm Shopee, Lazada, Gojek và TikTok. Sau bước merge, bộ dữ liệu tổng hợp hiện gồm 6 ứng dụng: MoMo, Grab, Shopee, Lazada, Gojek và TikTok."
    )
    doc.add_paragraph(
        "Bên cạnh dữ liệu raw, nhóm cũng đồng bộ các file annotation và báo cáo thống kê để phục vụ các bước auto-label, build review queue và finalization."
    )

    doc.add_heading("2.2 Xây dựng quy trình review ưu tiên", level=2)
    doc.add_paragraph(
        "Nhóm không review thủ công toàn bộ queue còn lại, mà chuyển sang chiến lược review có ưu tiên. Trước hết nhóm tạo sample 1.000 dòng đáng review nhất để cải thiện tác vụ user_need, sau đó tạo thêm sample 500 dòng chuyên xử lý các trường hợp khó về sentiment như score-text mismatch, mixed polarity cues, short text và positive/neutral pending."
    )
    doc.add_paragraph(
        "Cách làm này giúp giảm đáng kể khối lượng review, nhưng vẫn tác động trực tiếp lên các lớp hiếm và các trường hợp mô hình dễ gán nhãn sai."
    )

    doc.add_heading("2.3 Huấn luyện và benchmark mô hình", level=2)
    doc.add_paragraph(
        "Nhóm huấn luyện lại hai baseline chính là TF-IDF + Logistic Regression và TF-IDF + LinearSVM trên nhiều mốc dữ liệu: v3_progress, v4_priority1000 và v5_sentiment500. Kết quả benchmark được dùng để so sánh riêng cho từng tác vụ thay vì chỉ nhìn một metric tổng quát."
    )
    doc.add_paragraph(
        "Sau các vòng review, nhóm nhận thấy user_need tiếp tục cải thiện rõ rệt, trong khi sentiment có phục hồi ở mốc v5 so với v4 nhưng vẫn chưa vượt mốc tốt nhất trước đó ở v3_progress."
    )

    doc.add_heading("2.4 Quản lý artifact phục vụ deploy", level=2)
    doc.add_paragraph(
        "Nhóm đã tổ chức lại artifact theo hai lớp: deployment/current chỉ giữ bản đang ưu tiên deploy và deployment/releases lưu lịch sử các phiên bản cũ. Ngoài ra, nhóm bổ sung release index để theo dõi nhanh dataset, model và benchmark của từng release."
    )

    doc.add_heading("3. KẾT QUẢ ĐẠT ĐƯỢC", level=1)
    doc.add_heading("3.1 Kết quả dữ liệu", level=2)
    doc.add_paragraph(
        f"Tính đến mốc v5_sentiment500, bộ gold dataset đạt {read_dataset_len(project_root() / 'data/processed/google_play_reviews_gold_v5_sentiment500.csv'):,} dòng. "
        f"Số dòng manual keep là {stats_v5['manual_keep']}, auto keep là {stats_v5['auto_keep']}, số dòng còn needs_review là {stats_v5['needs_review']} và số dòng bị drop là {stats_v5['drop']}."
    )
    doc.add_paragraph(
        "Việc review ưu tiên đã giúp tăng chất lượng nhãn mà không cần đọc lại toàn bộ queue 16k. Đây là kết quả quan trọng nhất của tuần 3 vì tạo ra nền tảng dữ liệu tốt hơn cho các vòng huấn luyện tiếp theo."
    )
    doc.add_picture(str(progress_image), width=Inches(6.3))
    caption = doc.add_paragraph("Hình 1. Tóm tắt tiến độ dữ liệu qua các mốc v3, v4 và v5.")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("3.2 Kết quả train model", level=2)
    doc.add_paragraph(
        "Kết quả benchmark cho thấy mô hình tốt nhất hiện tại không nằm cùng một checkpoint cho cả hai tác vụ. Với sentiment, checkpoint v3_progress vẫn cho macro-F1 tốt nhất ở Logistic Regression. Với user_need, checkpoint v5_sentiment500 đang là tốt nhất với LinearSVM."
    )
    doc.add_picture(str(metrics_image), width=Inches(6.3))
    caption = doc.add_paragraph("Hình 2. Kết quả train model qua các mốc benchmark chính.")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER

    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Mốc"
    hdr[1].text = "Sentiment tốt nhất"
    hdr[2].text = "User_need tốt nhất"
    hdr[3].text = "Nhận xét"

    rows = [
        (
            "v3_progress",
            f"LR macro-F1 {benchmark_v3['sentiment']['TF-IDF + Logistic Regression']['macro_f1']}",
            f"SVM macro-F1 {benchmark_v3['user_need']['TF-IDF + LinearSVM']['macro_f1']}",
            "Sentiment tốt nhất hiện tại",
        ),
        (
            "v5_sentiment500",
            f"LR macro-F1 {benchmark_v5['sentiment']['TF-IDF + Logistic Regression']['macro_f1']}",
            f"SVM macro-F1 {benchmark_v5['user_need']['TF-IDF + LinearSVM']['macro_f1']}",
            "User_need tốt nhất hiện tại",
        ),
    ]
    for row_data in rows:
        row_cells = table.add_row().cells
        for idx, value in enumerate(row_data):
            row_cells[idx].text = value

    doc.add_heading("3.3 Kết quả về release và artifact", level=2)
    doc.add_paragraph(
        "Nhóm đã đồng bộ artifact vào deployment/current và lưu release cũ vào deployment/releases. Ngoài ra deployment/releases/INDEX.md được dùng để xem nhanh toàn bộ lịch sử release."
    )

    doc.add_heading("4. ĐÁNH GIÁ NGẮN GỌN", level=1)
    doc.add_paragraph(
        "Tuần 3 đạt tiến bộ rõ rệt về quy mô và chất lượng dữ liệu. Điểm mạnh nhất là bài toán user_need được cải thiện ổn định sau các vòng review ưu tiên. Tuy nhiên, sentiment vẫn cho thấy trade-off giữa dữ liệu nhiều hơn và độ khó của bài toán, nên chưa thể khẳng định checkpoint mới nhất là tốt nhất cho mọi tác vụ."
    )

    doc.add_heading("5. HƯỚNG ĐI TIẾP THEO", level=1)
    doc.add_paragraph(
        "1. Chốt tiêu chí deployment: nếu ưu tiên hiệu quả thực tế trước mắt, nhóm có thể dùng sentiment model từ v3_progress và user_need model từ v5_sentiment500."
    )
    doc.add_paragraph(
        "2. Nếu cần đồng bộ cả hai tác vụ trên cùng một checkpoint, nhóm sẽ review thêm một tập nhỏ các trường hợp khó về sentiment trước khi promote artifact mới vào deployment/current."
    )
    doc.add_paragraph(
        "3. Hoàn thiện báo cáo học thuật: mô tả rõ chiến lược gold + silver, lý do chọn dữ liệu đa nguồn và cách quản lý artifact bằng deployment/current, deployment/releases và release index."
    )

    doc.add_heading("6. TÀI LIỆU ĐÍNH KÈM", level=1)
    doc.add_paragraph("Các file quan trọng dùng cho tuần 3 gồm:")
    attachments = [
        "reports/benchmarks/google_play_gold_v3_progress/comparison.md",
        "reports/benchmarks/google_play_gold_v5_sentiment500/comparison.md",
        "reports/google_play_reviews_finalization_v5_sentiment500.md",
        "deployment/current/DEPLOYMENT_ARTIFACTS.md",
        "deployment/releases/INDEX.md",
    ]
    for item in attachments:
        doc.add_paragraph(item, style="List Bullet")

    doc.save(output_path)


def main() -> None:
    root = project_root()
    out_dir = reports_dir(root)
    ensure_dir(out_dir)

    benchmark_v3 = parse_benchmark_report(root / "reports/benchmarks/google_play_gold_v3_progress/comparison.md")
    benchmark_v4 = parse_benchmark_report(root / "reports/benchmarks/google_play_gold_v4_priority1000/comparison.md")
    benchmark_v5 = parse_benchmark_report(root / "reports/benchmarks/google_play_gold_v5_sentiment500/comparison.md")
    stats_v5 = parse_finalization_report(root / "reports/google_play_reviews_finalization_v5_sentiment500.md")

    progress_image = out_dir / "tuan3_tien_do_du_lieu.png"
    draw_table_image(
        progress_image,
        "Tien do du lieu va review",
        ["Moc", "Gold rows", "Manual keep", "Needs review"],
        [
            ["v3_progress", str(read_dataset_len(root / "data/processed/google_play_reviews_gold_v3_progress.csv")), "3659", "5030"],
            ["v4_priority1000", str(read_dataset_len(root / "data/processed/google_play_reviews_gold_v4_priority1000.csv")), "4659", "4030"],
            ["v5_sentiment500", str(read_dataset_len(root / "data/processed/google_play_reviews_gold_v5_sentiment500.csv")), stats_v5["manual_keep"], stats_v5["needs_review"]],
        ],
        [230, 190, 190, 190],
    )

    metrics_image = out_dir / "tuan3_ket_qua_train_model.png"
    draw_table_image(
        metrics_image,
        "Ket qua train model",
        ["Moc", "Sentiment best", "Macro-F1", "User_need best", "Macro-F1"],
        [
            [
                "v3_progress",
                "LR",
                benchmark_v3["sentiment"]["TF-IDF + Logistic Regression"]["macro_f1"],
                "SVM",
                benchmark_v3["user_need"]["TF-IDF + LinearSVM"]["macro_f1"],
            ],
            [
                "v4_priority1000",
                "SVM",
                benchmark_v4["sentiment"]["TF-IDF + LinearSVM"]["macro_f1"],
                "SVM",
                benchmark_v4["user_need"]["TF-IDF + LinearSVM"]["macro_f1"],
            ],
            [
                "v5_sentiment500",
                "LR",
                benchmark_v5["sentiment"]["TF-IDF + Logistic Regression"]["macro_f1"],
                "SVM",
                benchmark_v5["user_need"]["TF-IDF + LinearSVM"]["macro_f1"],
            ],
        ],
        [220, 220, 150, 220, 150],
    )

    build_docx(
        out_dir / "BAO_CAO_TUAN_3.docx",
        metrics_image,
        progress_image,
        benchmark_v3,
        benchmark_v5,
        stats_v5,
    )

    summary_md = out_dir / "BAO_CAO_TUAN_3_TOM_TAT.md"
    summary_md.write_text(
        "\n".join(
            [
                "# Bao cao tuan 3",
                "",
                "- Bao cao docx: `reports/weekly/tuan_3/BAO_CAO_TUAN_3.docx`",
                "- Hinh tien do du lieu: `reports/weekly/tuan_3/tuan3_tien_do_du_lieu.png`",
                "- Hinh ket qua train model: `reports/weekly/tuan_3/tuan3_ket_qua_train_model.png`",
                "",
                "## Ket luan nhanh",
                "",
                "- Gold dataset hien tai: `12392` dong",
                "- Best sentiment hien tai van la `v3_progress + LR` voi macro-F1 `0.6674`",
                "- Best user_need hien tai la `v5_sentiment500 + SVM` voi macro-F1 `0.8229`",
            ]
        ),
        encoding="utf-8",
    )

    print(f"Output dir: {out_dir}")
    print(f"Docx: {out_dir / 'BAO_CAO_TUAN_3.docx'}")
    print(f"Metrics image: {metrics_image}")
    print(f"Progress image: {progress_image}")


if __name__ == "__main__":
    main()
