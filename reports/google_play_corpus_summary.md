# Tong hop thu thap review Google Play

- So app da crawl: `1`
- Muc tieu moi app: `2000` review giu lai
- Tong review giu lai: `2000`
- Ngon ngu / Quoc gia: `vi` / `vn`
- Thu tu lay review: `newest`
- So tu toi thieu moi review: `3`

## Theo tung app

| App | App ID | Fetched | Kept | Too short | Duplicate text | Duplicate review ID |
|---|---|---:|---:|---:|---:|---:|
| `MoMo` | `com.mservice.momotransfer` | 3200 | 2000 | 1107 | 37 | 0 |

## Goi y buoc tiep theo

1. Auto-label bo annotation-ready bang `scripts/auto_label_momo_dataset.py` voi duong dan moi.
2. Tao review queue thu cong cho cac dong bi danh dau.
3. Finalize thanh bo candidate/gold, sau do train lai baseline va so sanh.
