# Tom tat hang cho review thu cong

- Tong so dong trong bo du lieu: `194`
- Tong so dong can review: `99`

## Uu tien review

1. `possible_spam`
2. `mixed_signal`
3. `needs_manual_review`
4. `long_review`

## Dem theo primary_flag

| Flag | So luong |
|---|---:|
| `possible_spam` | 13 |
| `mixed_signal` | 1 |
| `needs_manual_review` | 70 |
| `long_review` | 15 |

## Dem theo tong so flag

| Flag | So luong |
|---|---:|
| `possible_spam` | 13 |
| `mixed_signal` | 1 |
| `needs_manual_review` | 70 |
| `long_review` | 28 |

## Cach xu ly nhanh

- `possible_spam`: xem co nen loai khoi bo du lieu khong.
- `mixed_signal`: doc lai ca sentiment va user_need.
- `needs_manual_review`: thuong la review tieu cuc nhung chua ro user_need.
- `long_review`: doc ky de chon y chinh de gan nhan.
