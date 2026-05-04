# Luu y tong hop cho do an

Tai lieu nay tong hop cac luu y quan trong khi mo rong du lieu, train model, va trinh bay phan deployment cho do an.

## 1. Nguon du lieu va pham vi deploy la hai viec khac nhau

- Viec thu thap review tu nhieu app khong co nghia la phai deploy toan bo cac app do.
- Cac app nhu `MoMo`, `Grab`, `Shopee`, `Lazada`, `Gojek`, `TikTok` chi la nguon du lieu train.
- San pham deploy cuoi cung van co the chi la `1 service NLP` nhan vao comment va tra ra:
  - `sentiment`
  - `user_need`

## 2. Khong can deploy tung ung dung nguon

He thong deploy trong do an co the duoc mo ta rat don gian:

- Input: 1 binh luan tieng Viet
- Xu ly: model phan loai
- Output:
  - muc do cam xuc
  - nhu cau nguoi dung

Ban khong can:

- chay app cua ben thu ba
- tich hop API cua tung app nguon
- deploy rieng cho `6` ung dung
- mo phong day du he thong van hanh cua cac nen tang do

## 3. Cach hieu dung ve du lieu da mo rong

- Du lieu da mo rong la de giam tinh trang thieu mau.
- Du lieu da nguon giup model hoc duoc nhieu cach dien dat hon.
- Du lieu da nguon khong phai la muc tieu deploy.
- Muc tieu deploy van la bo phan loai comment tong quat hoac gan voi domain muc tieu.

## 4. Neu de tai goc nghieng ve MoMo thi can trinh bay the nao

Neu hoi dong hoi tai sao lai lay them review tu app khac, co the trinh bay:

- Du lieu `MoMo` ban dau qua it, khong du de train model on dinh.
- Vi vay can mo rong bang du lieu cung tinh chat tu cac app dich vu so va nen tang di dong.
- Muc dich la tang do phong phu ngon ngu va tinh robust cua model.
- Trong qua trinh danh gia, van uu tien xem ky hieu qua tren tap gan voi mien muc tieu neu can.

Noi ngan gon:

- `MoMo` la bai toan chinh hoac mien tham chieu chinh.
- Cac app khac la nguon bo sung du lieu.

## 5. Khong nen noi qua da ve pham vi he thong

Trong bao cao va slide, nen tranh mo ta theo huong:

- he thong duoc deploy cho tat ca nen tang thuong mai dien tu, goi xe, vi dien tu, mang xa hoi

Vi cach noi do de bi hoi:

- vay co tich hop du lieu thoi gian thuc khong
- co ket noi den he thong tung app khong
- co phan quyen hay API rieng khong

Nen mo ta an toan hon:

- he thong demo la mot service phan tich binh luan tieng Viet
- duoc huan luyen tren tap du lieu da nguon de tang do phu ngon ngu
- co the ap dung cho comment cua ung dung di dong hoac nen tang dich vu so

## 6. Luu y khi bao ve ve mat du lieu

- Khong nen khang dinh model "danh cho rieng MoMo" neu du lieu train da rat da nguon.
- Nen noi ro day la bo du lieu da nguon, trong do co mien chinh va mien bo sung.
- Neu can chat che hon, nen giu rieng mot tap test gan voi domain muc tieu.

## 7. Luu y khi bao ve ve mat metric

- Accuracy cao tren tap nho chua chac dang tin.
- Can uu tien them:
  - `macro_f1`
  - phan bo nhan
  - so luong mau cho tung lop
- Voi bai toan `user_need`, can dac biet de y cac lop hiem nhu:
  - `feature_request`
  - `support_need`
  - `bug_report`

## 8. Huong lam viec thuc te nen ap dung

Thay vi review tay tat ca cac dong:

- giu 1 tap `gold` nho nhung sach
- dung them tap `silver` lon hon de train
- review uu tien cac dong:
  - nhan hiem
  - de nham lan
  - long review
  - case `other` nhung co dau hieu bug / support / feature / service

Day la ly do da tao them sample `1000` dong uu tien de review thay vi om toan bo queue pending.

## 9. Cach mo ta deployment cho dep va dung

Co the mo ta he thong deploy nhu sau:

- Frontend hoac API nhan comment dau vao
- Model `TF-IDF + LinearSVM` du doan:
  - `sentiment`
  - `user_need`
- Ket qua tra ve de phuc vu dashboard, review triage, hoac demo nghiep vu

Mot cau mo ta an toan:

`He thong duoc deploy duoi dang mot dich vu phan loai binh luan tieng Viet, huan luyen tren tap du lieu da nguon de tang kha nang tong quat hoa.`

## 10. Cach tra loi nhanh neu hoi dong hoi

Neu hoi:

`Tai sao lay du lieu tu nhieu app?`

Co the tra loi:

`Vi du lieu goc cua bai toan qua it, nen em mo rong bang review tu nhieu ung dung di dong co kieu ngon nguong tuong tu de model hoc on dinh hon. Phan deploy cuoi cung van chi la mot service phan loai comment, khong phai deploy tung ung dung nguon.`

Neu hoi:

`Co phai he thong cua em deploy cho tat ca app do khong?`

Co the tra loi:

`Khong. Cac app do chi dong vai tro nguon du lieu huan luyen. He thong deploy cuoi cung chi la mot model/dich vu phan tich comment tieng Viet.`

## 11. Ket luan ngan

- da nguon du lieu khong dong nghia voi da he thong deploy
- deploy chi can 1 service NLP
- nen trinh bay ro su khac nhau giua:
  - nguon du lieu
  - model huan luyen
  - he thong demo/deploy

## 12. Luu y ve artifact de nop va demo

- Nen uu tien lay artifact tu `deployment/current/` thay vi di tim lai trong nhieu thu muc `models/`, `reports/`, `data/processed/`.
- Thu muc `deployment/current/` hien duoc dung nhu moc artifact moi nhat de:
  - trich xuat dataset train
  - trich xuat model deploy
  - dinh kem bao cao benchmark/finalization
- Hien tai deployment dang dung 2 model rieng:
  - `sentiment`: `TF-IDF + Logistic Regression`
  - `user_need`: `TF-IDF + LinearSVM`
- Dieu nay hoan toan binh thuong, vi 2 task co the co model tot nhat khac nhau.
- Khi co dataset/model moi tot hon:
  - thay artifact trong `deployment/current/`
  - luu ban cu vao `deployment/releases/`
- Khong nen de nhieu dataset/model cu nam lung tung trong `deployment/current/`, vi de gay nham khi demo va nop bai.
- Neu can tra cuu lich su artifact, uu tien xem `deployment/releases/INDEX.md` truoc.
- Sau moc review uu tien `1000` dong:
  - `user_need` cai thien ro
  - `sentiment` giam nhe
  - vi vay neu cap nhat deployment, can noi ro tieu chi uu tien la gi thay vi chi nhin 1 metric tong quat.
- Sau moc review them `500` dong sentiment:
  - `sentiment` co hoi lai so voi `v4`
  - nhung van chua vuot moc `v3_progress`
  - `user_need` tiep tuc tang va dat moc tot nhat
- Neu hoi dong hoi tai sao chua doi artifact deploy ngay, co the tra loi:
  - vi hien tai co trade-off giua `sentiment` va `user_need`
  - can uu tien ro tieu chi deployment truoc khi promote ban moi vao `deployment/current`
- Sau khi chot deploy som, co the trinh bay rang nhom dang dung cach chon `best model theo tung task`:
  - `sentiment` lay tu `v3_progress`
  - `user_need` lay tu `v5_sentiment500`
- Day la mot lua chon hop ly trong MLOps khi hai task co checkpoint tot nhat khac nhau.
