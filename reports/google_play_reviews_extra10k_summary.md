# Tong hop thu thap review Google Play

- So app da crawl: `4`
- Muc tieu moi app: `2500` review giu lai
- Tong review giu lai: `10000`
- Ngon ngu / Quoc gia: `vi` / `vn`
- Thu tu lay review: `newest`
- So tu toi thieu moi review: `3`

## Theo tung app

| App | App ID | Fetched | Kept | Too short | Duplicate text | Duplicate review ID |
|---|---|---:|---:|---:|---:|---:|
| `Shopee` | `com.shopee.vn` | 3800 | 2500 | 1060 | 50 | 0 |
| `Lazada` | `com.lazada.android` | 3400 | 2500 | 705 | 61 | 0 |
| `Gojek` | `com.gojek.app` | 3800 | 2500 | 1150 | 126 | 0 |
| `TikTok` | `com.ss.android.ugc.trill` | 3800 | 2500 | 1133 | 83 | 0 |

## Goi y buoc tiep theo

1. Auto-label bo annotation-ready bang `scripts/auto_label_momo_dataset.py` voi duong dan moi.
2. Tao review queue thu cong cho cac dong bi danh dau.
3. Finalize thanh bo candidate/gold, sau do train lai baseline va so sanh.
