# Dinh nghia nhan

## Sentiment labels

| Label | Y nghia ngan gon | Khi nao dung |
|---|---|---|
| `positive` | Hai long, khen ngoi | Khi comment co sac thai tich cuc ro rang |
| `negative` | Khong hai long, phan nan | Khi comment co sac thai tieu cuc ro rang |
| `neutral` | Trung tinh, hoi thong tin, mo ta | Khi khong co cam xuc ro rang |

## User-need labels

| Label | Y nghia ngan gon | Khi nao dung |
|---|---|---|
| `feature_request` | De xuat them hoac cai tien tinh nang | Khi nguoi dung mong muon chuc nang moi |
| `bug_report` | Bao loi ky thuat, sai chuc nang | Khi he thong crash, treo, hong, khong chay |
| `support_need` | Can huong dan hoac giai dap | Khi nguoi dung xin tro giup hoac hoi cach dung |
| `service_complaint` | Phan nan ve dich vu, quy trinh, van hanh | Khi van de nam o giao hang, CSKH, chinh sach |
| `other` | Khong ro nhu cau hoac khong thuoc nhom nao | Khi comment mo ho, qua ngan, khong du thong tin |

## Uu tien gan nhan

Neu comment gay phan van:

1. `bug_report` uu tien hon `service_complaint` khi co loi he thong ro rang.
2. `support_need` dung khi nguoi dung dang xin tro giup, khong chi don thuan phan nan.
3. `other` la lua chon an toan khi comment khong du bang chung.
