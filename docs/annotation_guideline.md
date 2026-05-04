# Huong dan gan nhan du lieu

## 1. Muc tieu

Tai lieu nay quy dinh cach gan nhan cho bo du lieu binh luan tieng Viet phuc vu 2 bai toan:

- phan loai cam xuc (`sentiment`)
- phat hien nhu cau nguoi dung (`user_need`)

Muc tieu la giu cach gan nhan nhat quan, de tai lap va de mo rong sau nay.

## 2. Don vi gan nhan

- Moi dong du lieu la 1 binh luan hoac 1 review.
- Moi binh luan duoc gan 2 nhan:
  - 1 nhan `sentiment`
  - 1 nhan `user_need`

## 3. Lam sach toi thieu truoc khi gan nhan

Chi thuc hien cac buoc don gian sau:

- loai bo comment rong hoac chi co ky tu vo nghia
- giu nguyen y nghia goc cua comment
- khong sua loi chinh ta neu van hieu duoc noi dung
- giu lai emoji neu emoji the hien cam xuc ro rang

## 4. Nhan sentiment

### 4.1 `positive`

Gan nhan `positive` khi binh luan the hien danh gia tich cuc, hai long, khen ngoi hoac xac nhan trai nghiem tot.

Vi du:

- "App dung rat muot, toi rat hai long"
- "Giao hang nhanh, san pham on"

### 4.2 `negative`

Gan nhan `negative` khi binh luan the hien khong hai long, phan nan, chi trich, buc xuc, that vong hoac trai nghiem xau.

Vi du:

- "Ung dung hay bi vang ra"
- "Dat hang xong ma giao qua lau"

### 4.3 `neutral`

Gan nhan `neutral` khi binh luan mang tinh mo ta, hoi thong tin, thong bao trung lap, hoac khong bieu lo cam xuc ro rang.

Vi du:

- "Cho hoi cach doi mat khau"
- "Da cap nhat phien ban moi"

## 5. Nhan user_need

Giai doan dau su dung bo nhan rut gon gom 5 lop.

### 5.1 `feature_request`

Dung khi nguoi dung de xuat them tinh nang moi, cai tien giao dien, them tuy chon, mo rong chuc nang.

Dau hieu thuong gap:

- "nen them"
- "mong co them"
- "gia ma app co"

Vi du:

- "Nen them che do toi"
- "Mong shop co bo loc theo gia"

### 5.2 `bug_report`

Dung khi nguoi dung mo ta loi he thong, su co ky thuat, crash, treo app, sai chuc nang, khong dang nhap duoc, khong thanh toan duoc.

Dau hieu thuong gap:

- "bi loi"
- "khong vao duoc"
- "hay vang ra"
- "khong hoat dong"

Vi du:

- "App cap nhat xong thi khong dang nhap duoc"
- "Bam thanh toan ma khong phan hoi"

### 5.3 `support_need`

Dung khi nguoi dung can huong dan, can tro giup, hoi cach su dung, hoi cach xu ly van de nhung chua mo ta mot loi ky thuat cu the.

Dau hieu thuong gap:

- "cho hoi"
- "lam sao de"
- "ai huong dan giup"

Vi du:

- "Cho minh hoi cach doi tra hang"
- "Lam sao de doi so dien thoai"

### 5.4 `service_complaint`

Dung khi nguoi dung phan nan ve dich vu, quy trinh, chat luong phuc vu, giao hang, cham soc khach hang, gia ca, chinh sach.

Khac voi `bug_report`:

- `bug_report` nghieng ve loi he thong, loi chuc nang
- `service_complaint` nghieng ve van hanh, quy trinh, con nguoi, chat luong dich vu

Vi du:

- "Nhan vien ho tro qua cham"
- "Giao hang tre ma khong ai lien he"

### 5.5 `other`

Dung khi binh luan khong thuoc 4 nhom tren, qua mo ho, qua ngan, thieu ngu canh, hoac chi la nhan xet chung khong co nhu cau hanh dong ro rang.

Vi du:

- "Tam duoc"
- "Ok"
- "Sao cung duoc"

## 6. Quy tac xu ly truong hop dac biet

### 6.1 Comment co nhieu y

Neu comment vua co cam xuc vua co nhu cau, van gan du 2 nhan nhu binh thuong:

- `sentiment`: chon cam xuc tong the
- `user_need`: chon nhu cau noi bat nhat de hanh dong

Vi du:

- "App dung tot nhung can them dang nhap bang Google"
  - `sentiment = positive`
  - `user_need = feature_request`

### 6.2 Comment vua bao loi vua phan nan dich vu

Uu tien nhan theo noi dung co tinh hanh dong truc tiep hon:

- neu trong tam la loi he thong thi gan `bug_report`
- neu trong tam la thai do phuc vu, giao hang, quy trinh thi gan `service_complaint`

### 6.3 Comment chi co 1-2 tu

Neu khong du thong tin:

- `sentiment`: co the gan theo y nghia ro rang neu co
- `user_need`: uu tien `other`

Vi du:

- "Rat te" -> `negative`, `other`
- "Tot" -> `positive`, `other`

### 6.4 Comment mang nhieu cam xuc

Chon cam xuc chiem uu the hoac ket luan cuoi cung cua nguoi viet.

Vi du:

- "Luc dau dung duoc, gio thi loi lien tuc" -> `negative`

## 7. Thu tu gan nhan de tranh nham

Khi doc 1 comment, nen lam theo thu tu sau:

1. Xac dinh comment co cam xuc ro rang khong.
2. Xac dinh comment co nhu cau hanh dong nao ro nhat khong.
3. Neu khong chac ve `user_need`, tam gan `other`.
4. Danh dau comment mo ho de xem xet lai sau.

## 8. Nguyen tac nhat quan

- Khong doan them y neu comment khong noi ro.
- Khong dua vao thong tin ben ngoai comment.
- Uu tien quy tac don gian, de lap lai.
- Neu co 2 nguoi gan nhan, can luu lai cac truong hop bat dong de cap nhat guideline.

## 9. De xuat pilot dataset

Cho vong dau, nen thu:

- 200 den 500 comment
- co du ca comment tich cuc, tieu cuc va trung tinh
- uu tien comment dai hon 3 tu
- sau pilot se dieu chinh guideline neu can
