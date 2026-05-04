# Tom tat hang cho review thu cong

- Tong so dong trong bo du lieu: `16000`
- Tong so dong can review: `8767`

## Uu tien review

1. `possible_spam`
2. `mixed_signal`
3. `needs_manual_review`
4. `long_review`

## Dem theo primary_flag

| Flag | So luong |
|---|---:|
| `possible_spam` | 71 |
| `mixed_signal` | 214 |
| `needs_manual_review` | 7425 |
| `long_review` | 1057 |

## Dem theo tong so flag

| Flag | So luong |
|---|---:|
| `possible_spam` | 71 |
| `mixed_signal` | 220 |
| `needs_manual_review` | 7425 |
| `long_review` | 1901 |

## Cach xu ly nhanh

- `possible_spam`: xem co nen loai khoi bo du lieu khong.
- `mixed_signal`: doc lai ca sentiment va user_need.
- `needs_manual_review`: thuong la review tieu cuc nhung chua ro user_need.
- `long_review`: doc ky de chon y chinh de gan nhan.
