# Tom tat bo du lieu pilot MoMo

## Cach tao

Bo du lieu nay duoc tao bang script:

- `scripts/fetch_momo_reviews.py`

Nguon:

- Google Play review cua app `MoMo`
- App id: `com.mservice.momotransfer`
- Ngon ngu: `vi`
- Quoc gia: `vn`
- Thu tu lay review: `newest`

## Ket qua tao bo du lieu

Lan tao hien tai:

- so review yeu cau: `350`
- so review sau khi loc va bo trung: `194`
- so dong dua vao file annotation: `194`

## Phan bo diem sao trong file annotation

| Score | So luong |
|---|---:|
| 1 | 114 |
| 2 | 10 |
| 3 | 2 |
| 4 | 10 |
| 5 | 58 |

## Nhan xet nhanh

- Du lieu nghieng manh ve review tieu cuc, phu hop de khai thac `bug_report` va `service_complaint`.
- Van co review tich cuc de gan nhan `positive`.
- Co mot so comment nhieu y, noi dung dai, hoac co dau hieu spam/promo, can danh dau trong cot `note`.
- Bo du lieu nay rat hop de lam pilot, nhung truoc khi train chinh thuc nen ra soat lai mot vong.

## Cach dung de gan nhan

Mo file:

- `annotations/momo_pilot_dataset.csv`

Gan nhan cho 2 cot:

- `sentiment`
- `user_need`

Neu can ghi chu truong hop kho, dung cot:

- `note`
