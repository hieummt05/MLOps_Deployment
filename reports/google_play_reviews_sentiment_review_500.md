# Mau review bo sung cho sentiment

- Nguon queue: `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành/annotations/google_play_reviews_corpus_16k_review_queue_v4_priority1000.csv`
- So dong duoc chon: `500`
- So batch tao ra: `5`

## Phan bo theo app

- `Gojek`: `134`
- `Lazada`: `133`
- `Shopee`: `125`
- `TikTok`: `108`

## Phan bo theo sentiment heuristic

- `negative`: `401`
- `positive`: `85`
- `neutral`: `14`

## Phan bo theo priority bucket

- `critical_sentiment`: `372`
- `high_value_sentiment`: `75`
- `useful_sentiment`: `53`

## Ly do chon pho bien

- `needs_manual_review`: `372`
- `long_text`: `359`
- `mixed_polarity_cues`: `350`
- `negative_with_positive_cue`: `342`
- `long_review`: `128`
- `rare_positive_pending`: `85`
- `very_short_text`: `49`
- `positive_with_negative_cue`: `48`
- `mild_short_phrase`: `47`
- `score_text_mismatch`: `35`

## Phan bo theo primary_flag

- `needs_manual_review`: `372`
- `long_review`: `128`

## Cach dung

```bash
./.mlops-venv/bin/python scripts/review_all_batches.py \
  --input-dir annotations/sentiment_review_500_batches \
  --output-dir annotations/sentiment_review_500_batches_reviewed
```
