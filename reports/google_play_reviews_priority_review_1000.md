# Mau 1000 dong uu tien de review

- Nguon queue: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/annotations/google_play_reviews_corpus_16k_review_queue_merged.csv`
- So dong duoc chon: `1000`
- So batch tao ra: `5`

## Phan bo theo app

- `Gojek`: `231`
- `Lazada`: `308`
- `Shopee`: `271`
- `TikTok`: `190`

## Phan bo theo user_need heuristic

- `other`: `582`
- `service_complaint`: `202`
- `bug_report`: `92`
- `feature_request`: `92`
- `support_need`: `32`

## Phan bo theo priority_bucket

- `critical_ambiguity`: `718`
- `high_value`: `190`
- `useful`: `92`

## Phan bo theo primary_flag

- `needs_manual_review`: `538`
- `long_review`: `462`

## Cach dung

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py \
  --input-dir annotations/priority_review_1000_batches \
  --output-dir annotations/priority_review_1000_batches_reviewed
```

Sau khi review xong, merge vao queue chinh bang:

```bash
./.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py \
  --reviewed-dir annotations/priority_review_1000_batches_reviewed \
  --output annotations/google_play_reviews_corpus_16k_review_queue_priority_merged.csv
```
