# Quy tac lam viec cho do an

Tai lieu nay quy dinh cach ghi chep, luu artifact, va cap nhat deployment trong qua trinh lam do an.

## 1. Phan tach tai lieu

- `docs/HUONG_DAN_MO_RONG_DU_LIEU_VA_BENCHMARK.md` chi dung de tong hop nhung gi da lam.
- `docs/LUU_Y_DO_AN.md` chi dung de ghi cac luu y cho viet bao cao, slide, va bao ve.
- File nay dung de ghi quy tac lam viec va quy uoc cap nhat artifact.

## 2. Nguyen tac cap nhat bao cao

- Bao cao khong ghi quy tac hay huong dan noi bo.
- Bao cao chi ghi:
  - da them gi
  - da chay gi
  - tao ra file nao
  - ket qua ra sao

## 3. Nguyen tac cap nhat note

- Neu co diem can than trong viet bao cao hoac bao ve, ghi vao `docs/LUU_Y_DO_AN.md`.
- Khong tron luu y vao file bao cao tong hop.

## 4. Nguyen tac deployment

- `deployment/current/` chi giu artifact moi nhat dang uu tien cho deploy.
- Neu dataset moi tot hon dataset cu:
  - thay dataset trong `deployment/current/`
  - khong giu ban cu trong `current/`
- Neu model moi tot hon model cu:
  - thay model trong `deployment/current/`
  - khong giu ban cu trong `current/`

## 5. Nguyen tac release

- Truoc khi cap nhat `deployment/current/`, ban cu phai duoc archive vao `deployment/releases/`.
- Moi release nen chua:
  - dataset
  - sentiment model
  - user_need model
  - benchmark report
  - finalization report
  - manifest

## 6. Release index

- `deployment/releases/INDEX.md` la file tong hop release chinh.
- Khi co release moi, can cap nhat lai index nay.

## 7. Lenh uu tien khi co artifact moi

```bash
./.mlops-venv/bin/python scripts/sync_deployment_artifacts.py
./.mlops-venv/bin/python scripts/build_release_index.py
```

## 8. Nguyen tac dat uu tien artifact

- Neu co nhieu model cho cac task khac nhau, co the chon model tot nhat rieng cho tung task.
- Vi du:
  - `sentiment` dung 1 model
  - `user_need` dung model khac
- Dieu nay duoc phep neu benchmark cho thay lua chon do tot hon.

## 9. Muc tieu cuoi

- De nhin vao `deployment/current/` la biet ngay ban dang deploy la ban nao.
- De nhin vao `deployment/releases/INDEX.md` la biet lich su cac ban cu.
- De nhin vao bao cao la biet da lam nhung gi.
- De nhin vao file luu y la biet can chu y gi khi viet bao cao va bao ve.
