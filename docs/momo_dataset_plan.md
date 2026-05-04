# Ke hoach bo du lieu MoMo

## Nguon du lieu

Bo du lieu pilot nay su dung review cua app `MoMo` tren `Google Play`.

- App name: `MoMo`
- App id: `com.mservice.momotransfer`
- Source: `google_play`
- Ngon ngu uu tien: `vi`
- Quoc gia uu tien: `vn`

## Tai sao chon MoMo

- Review gan truc tiep voi hanh vi san pham.
- Nhieu comment de map vao `bug_report`, `support_need`, `service_complaint`, `feature_request`.
- It phu thuoc ngu canh ngoai comment hon Facebook.
- Phu hop cho bai toan sentiment va user-need detection.

## Cau truc bo du lieu

### 1. Tap du lieu thô

File de xuat:

- `data/raw/momo_google_play_reviews.csv`

Muc dich:

- luu review goc da duoc loc co ban
- phuc vu kiem tra lai nguon du lieu

### 2. Tap du lieu de gan nhan

File de xuat:

- `annotations/momo_pilot_dataset.csv`

Muc dich:

- dung de gan nhan thu cong cho 2 cot:
  - `sentiment`
  - `user_need`

## Quy tac thu nghiem cho vong pilot

- Lay 200 review dau tien sau khi da loc va bo trung.
- Loai cac comment qua ngan duoi 3 tu.
- Giu lai diem sao `score` de tham khao, nhung khong dung diem sao lam nhan vang.
- Neu 1 review mo ho thi duoc gan `other`.

## Nhung gi nen lam tiep theo

1. Gan nhan 50 dong dau de kiem tra guideline.
2. Xem lai cac truong hop kho.
3. Dieu chinh guideline neu can.
4. Gan nhan tiep den 200 dong.
5. Thong ke phan bo nhan truoc khi train baseline.
