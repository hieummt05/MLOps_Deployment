#!/usr/bin/env python3
"""Auto-label MoMo review CSV with heuristic sentiment and user-need rules."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path


SENTIMENT_LABELS = ("positive", "negative", "neutral")
USER_NEED_LABELS = (
    "feature_request",
    "bug_report",
    "support_need",
    "service_complaint",
    "other",
)


FEATURE_PATTERNS = [
    r"\bn(ê|e)n th(ê|e)m\b",
    r"\bmong\b",
    r"\bgi(a|á) m(a|à)\b",
    r"\bth(ê|e)m t(i|í)nh n(a|ă)ng\b",
    r"\bc(ầ|a)n th(ê|e)m\b",
    r"\bđ(ề|e) ngh(ị|i)\b",
]

BUG_PATTERNS = [
    r"\bb(i|ị) l(ỗ|o)i\b",
    r"\blag\b",
    r"\bđ(o|ơ)r\b",
    r"\bđ(ứ|u)ng h(i|ì)nh\b",
    r"\bv(a|ă)ng\b",
    r"\bout ra\b",
    r"\bcrash\b",
    r"\btreo\b",
    r"\bkh(ắ|a)c ph(ụ|u)c\b",
    r"\bkh(ô|o)ng (?:v(a|à)o|đ(ă|a)ng nh(ậ|a)p|r(u|ú)t|chuy(ể|e)n|thanh to(a|á)n|li(e|ê)n k(ế|e)t) đư(ợ|o)c\b",
    r"\bko (?:v(a|à)o|đăng nhập|rút|chuyển|thanh toán|liên kết) đc\b",
    r"\bx(a|á)c th(ự|u)c\b",
    r"\bkhu(ô|o)n m(ặ|a)t\b",
    r"\bkh(ô|o)ng ho(ạ|a)t đ(ộ|o)ng\b",
    r"\bqu(e|é)t .* b(a|á)o l(ỗ|o)i\b",
    r"\bt(ả|a)i qu(a|á)i\b",
]

SUPPORT_PATTERNS = [
    r"\bcho m(i|ì)nh h(ỏ|o)i\b",
    r"\bcho h(ỏ|o)i\b",
    r"\bl(a|à)m sao\b",
    r"\bhư(ớ|o)ng d(ẫ|a)n\b",
    r"\bc(ầ|a)n h(ỗ|o) tr(ợ|o)\b",
    r"\bgi(u|ú)p m(i|ì)nh\b",
    r"\bai gi(u|ú)p\b",
    r"\btư v(ấ|a)n\b",
]

SERVICE_PATTERNS = [
    r"\bcskh\b",
    r"\bch(ă|a)m s(ó|o)c kh(a|á)ch h(a|à)ng\b",
    r"\bnh(a|â)n vi(ê|e)n\b",
    r"\bt(ổ|o)ng đ(a|à)i\b",
    r"\bh(ỗ|o) tr(ợ|o) .* ch(ậ|a)m\b",
    r"\bkh(ô|o)ng (?:ai )?(tr(ả|a) l(ờ|o)i|gi(ả|a)i quy(ế|e)t|nghe h(ỗ|o) tr(ợ|o))\b",
    r"\bko (?:ai )?(trả lời|giải quyết|nghe hỗ trợ)\b",
    r"\bg(ọ|o)i ho(a|à)i .* kh(ô|o)ng nghe\b",
    r"\bg(ọ|o)i ho(a|à)i .* ko nghe\b",
    r"\bch(ờ|o) .* l(a|â)u\b",
    r"\bho(a|à)n ti(ề|e)n\b",
    r"\bđ(ố|o)i so(a|á)t\b",
    r"\bvoucher\b",
    r"\bkhuy(ế|e)n m(a|ã)i\b",
    r"\bqu(ả|a)ng c(a|á)o\b",
    r"\bthu ph(i|í)\b",
    r"\bl(ừ|u)a đ(ả|a)o\b",
]

POSITIVE_PATTERNS = [
    r"\br(ấ|a)t ok\b",
    r"\bok\b",
    r"\bt(ố|o)t\b",
    r"\bti(ệ|e)n l(ợ|o)i\b",
    r"\bh(a|à)i l(ò|o)ng\b",
    r"\btr(ả|a)i nghi(ệ|e)m .* t(ố|o)t\b",
    r"\bmư(ợ|o)t\b",
    r"\buu đ(a|ã)i\b",
]

NEGATIVE_PATTERNS = [
    r"\bkh(ô|o)ng t(ố|o)t\b",
    r"\bko t(ố|o)t\b",
    r"\bkh(ô|o)ng (?:ok|ổn)\b",
    r"\bt(ệ|e)\b",
    r"\br(a|á)c\b",
    r"\bbực\b",
    r"\bphi(ề|e)n\b",
    r"\bkh(ô|o) ch(ị|i)u\b",
    r"\bm(ệ|e)t m(ỏ|o)i\b",
    r"\bl(a|à)o\b",
    r"\blừa đảo\b",
    r"\bth(ấ|a)t v(ọ|o)ng\b",
    r"\bgh(e|é)t\b",
    r"\bqu(a|á) ch(ậ|a)m\b",
]

SPAM_PATTERNS = [
    r"vaytotnhat",
    r"ki(ế|e)m \d+tr",
    r"good trang",
    r"http[s]?://",
    r"\bzalo\b.*\b\d{6,}\b",
]


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def contains_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def count_matches(text: str, patterns: list[str]) -> int:
    return sum(1 for pattern in patterns if re.search(pattern, text))


def infer_sentiment(text: str, score: str) -> tuple[str, str]:
    norm = normalize_text(text)
    pos_hits = count_matches(norm, POSITIVE_PATTERNS)
    neg_hits = count_matches(norm, NEGATIVE_PATTERNS) + count_matches(norm, BUG_PATTERNS)

    if pos_hits > neg_hits and pos_hits > 0:
        return "positive", "text_positive"
    if neg_hits > pos_hits and neg_hits > 0:
        return "negative", "text_negative"

    try:
        numeric_score = int(score)
    except ValueError:
        numeric_score = 3

    if numeric_score >= 4:
        return "positive", "score_positive"
    if numeric_score <= 2:
        return "negative", "score_negative"
    if contains_any(norm, SUPPORT_PATTERNS):
        return "neutral", "support_request"
    return "neutral", "score_neutral"


def infer_user_need(text: str) -> tuple[str, str]:
    norm = normalize_text(text)

    if contains_any(norm, FEATURE_PATTERNS):
        return "feature_request", "feature_pattern"
    if contains_any(norm, SUPPORT_PATTERNS):
        return "support_need", "support_pattern"
    if contains_any(norm, BUG_PATTERNS):
        return "bug_report", "bug_pattern"
    if contains_any(norm, SERVICE_PATTERNS):
        return "service_complaint", "service_pattern"
    return "other", "fallback_other"


def infer_flags(text: str, sentiment: str, user_need: str) -> list[str]:
    norm = normalize_text(text)
    flags: list[str] = []

    if contains_any(norm, SPAM_PATTERNS):
        flags.append("possible_spam")
    if len(text.split()) >= 40:
        flags.append("long_review")
    if sentiment == "positive" and user_need in {"bug_report", "service_complaint"}:
        flags.append("mixed_signal")
    if user_need == "other" and sentiment == "negative":
        flags.append("needs_manual_review")

    return flags


def auto_label_rows(rows: list[dict]) -> list[dict]:
    labeled_rows: list[dict] = []
    for row in rows:
        text = row.get("cleaned_text") or row.get("raw_text") or ""
        sentiment, sentiment_rule = infer_sentiment(text, row.get("score", ""))
        user_need, need_rule = infer_user_need(text)
        flags = infer_flags(text, sentiment, user_need)

        labeled_rows.append(
            {
                **row,
                "sentiment": row.get("sentiment") or sentiment,
                "user_need": row.get("user_need") or user_need,
                "label_source": "heuristic",
                "sentiment_rule": sentiment_rule,
                "user_need_rule": need_rule,
                "review_flags": ";".join(flags),
            }
        )
    return labeled_rows


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_report(rows: list[dict], report_path: Path) -> None:
    sentiment_counts = Counter(row["sentiment"] for row in rows)
    user_need_counts = Counter(row["user_need"] for row in rows)
    flag_counts = Counter(
        flag
        for row in rows
        for flag in row.get("review_flags", "").split(";")
        if flag
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8") as f:
        f.write("# Thong ke auto-label MoMo\n\n")
        f.write(f"- Tong so dong: `{len(rows)}`\n")
        f.write("- Nguon nhan: `heuristic`\n\n")

        f.write("## Phan bo sentiment\n\n")
        f.write("| Label | So luong |\n")
        f.write("|---|---:|\n")
        for label in SENTIMENT_LABELS:
            f.write(f"| `{label}` | {sentiment_counts.get(label, 0)} |\n")

        f.write("\n## Phan bo user_need\n\n")
        f.write("| Label | So luong |\n")
        f.write("|---|---:|\n")
        for label in USER_NEED_LABELS:
            f.write(f"| `{label}` | {user_need_counts.get(label, 0)} |\n")

        f.write("\n## Co can ra soat khong\n\n")
        if flag_counts:
            f.write("| Flag | So luong |\n")
            f.write("|---|---:|\n")
            for flag, count in sorted(flag_counts.items()):
                f.write(f"| `{flag}` | {count} |\n")
        else:
            f.write("Khong co dong nao bi danh dau.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="annotations/momo_pilot_dataset.csv",
        help="Input CSV to auto-label.",
    )
    parser.add_argument(
        "--output",
        default="annotations/momo_pilot_autolabeled.csv",
        help="Output CSV with heuristic labels.",
    )
    parser.add_argument(
        "--report",
        default="reports/momo_auto_label_stats.md",
        help="Markdown report with label distributions.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_csv(Path(args.input))
    labeled_rows = auto_label_rows(rows)
    write_csv(Path(args.output), labeled_rows)
    build_report(labeled_rows, Path(args.report))

    print(f"Input rows: {len(rows)}")
    print(f"Auto-labeled CSV: {args.output}")
    print(f"Stats report: {args.report}")


if __name__ == "__main__":
    main()
