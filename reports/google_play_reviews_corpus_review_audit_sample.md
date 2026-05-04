# Audit sample cho review tay

- Queue goc: `annotations/google_play_reviews_corpus_review_queue.csv`
- Queue Claude reviewed: `annotations/google_play_reviews_corpus_review_queue_claude_reviewed.csv`
- So dong trong file audit: `104`
- Gioi han moi nhom: `100`
- Seed: `42`

## Phan bo theo nhom

| Nhom | So dong duoc chon |
|---|---:|
| `service_complaint_to_other` | 49 |
| `bug_report_feature_request_swap` | 14 |
| `positive_to_negative` | 44 |

## Cach review nhanh

1. Xem cot `audit_categories` de biet vi sao dong nay duoc dua vao audit.
2. So sanh `original_*` voi `reviewed_*`.
3. Dien ket qua cuoi cung vao `audit_final_*` va `audit_note`.
4. Neu muon chap nhan nhan cua Claude, co the copy `reviewed_*` sang `audit_final_*`.
