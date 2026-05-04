# Bao cao finalization MoMo

- Tong so dong dau vao: `16000`
- So dong bi drop: `78`
- So dong manual keep: `3659`
- So dong auto keep: `7233`
- So dong chua review xong: `5030`
- So dong danh dau unsure: `0`
- Sentiment override: `3659`
- User-need override: `3659`

## Phan bo sentiment sau finalization

| Label | So luong |
|---|---:|
| `positive` | 4621 |
| `negative` | 10724 |
| `neutral` | 577 |

## Phan bo user_need sau finalization

| Label | So luong |
|---|---:|
| `feature_request` | 437 |
| `bug_report` | 2130 |
| `support_need` | 135 |
| `service_complaint` | 2406 |
| `other` | 10814 |

## Cach doc ket qua

- `auto_keep`: dong khong nam trong review queue, hoac chua can can thiep tay.
- `manual_keep`: dong da duoc nguoi review xac nhan giu lai.
- `needs_review`: dong nam trong queue nhung chua duoc chot.
- `drop`: dong nen loai khoi bo du lieu cuoi.
- `unsure`: dong can thao luan them truoc khi dua vao train.
