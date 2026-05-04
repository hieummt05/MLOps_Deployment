# Bao cao finalization MoMo

- Tong so dong dau vao: `16000`
- So dong bi drop: `49`
- So dong manual keep: `3488`
- So dong auto keep: `7233`
- So dong chua review xong: `5230`
- So dong danh dau unsure: `0`
- Sentiment override: `3488`
- User-need override: `3488`

## Phan bo sentiment sau finalization

| Label | So luong |
|---|---:|
| `positive` | 4712 |
| `negative` | 10668 |
| `neutral` | 571 |

## Phan bo user_need sau finalization

| Label | So luong |
|---|---:|
| `feature_request` | 431 |
| `bug_report` | 2114 |
| `support_need` | 132 |
| `service_complaint` | 2493 |
| `other` | 10781 |

## Cach doc ket qua

- `auto_keep`: dong khong nam trong review queue, hoac chua can can thiep tay.
- `manual_keep`: dong da duoc nguoi review xac nhan giu lai.
- `needs_review`: dong nam trong queue nhung chua duoc chot.
- `drop`: dong nen loai khoi bo du lieu cuoi.
- `unsure`: dong can thao luan them truoc khi dua vao train.
