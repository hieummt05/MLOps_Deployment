# 12 lỗi trước nghiệm thu · MLOps Serving 50K

Mốc so sánh: `965b0e50` trên WSL. Đã kiểm tra **local**, chưa push, chưa đo lại GCP. Không thay kiến trúc, ngưỡng, model, dữ liệu lịch sử hoặc cấu hình Production. Xem [các bước tự kiểm tra](NGHIEM_THU_50K.md) và [kịch bản quay](DEMO_50K.md).

## Đọc code theo đường đi của một request

Tên ngắn bên dưới trỏ tới file trong danh sách cuối trang. Từ giao diện, đọc hook gọi API → route FastAPI → service → MongoDB hoặc model. Khi bảo vệ, đưa ví dụ đầu vào, mô tả điều kiện rẽ nhánh, sau đó chỉ bằng chứng ở response và nơi lưu.

### Phiên đăng nhập, workspace và Bulk

- **03 — đăng xuất.** Trước đây cả project gồm key còn trong localStorage. `ProjectContext.tsx` lấy ID từ dữ liệu cũ, xóa đối tượng cũ, xác minh lại với API rồi chỉ giữ bản tóm tắt. `projects.py` bỏ key khỏi danh sách. Automation Hub mới dùng chi tiết để mô phỏng webhook. `AuthContext.tsx` dọn phiên, thay cây state, theo dõi storage và hạn JWT; `client.ts` kết hợp tín hiệu hủy của trang với tín hiệu hủy phiên. Lỗi 401 của đăng nhập hoặc webhook không tự làm logout nhầm. Playwright thử hai tab A → logout → B và 401 khi khôi phục workspace.
- **06 — Automation Hub.** ID đã chọn từng lấn át ID trên URL. `ConnectorsScreen.tsx` tạo lại màn hình khi đích đổi. `useConnectors.ts` ưu tiên URL, kiểm tra ID và quyền, hủy tải/poll cũ, đồng bộ context sau xác minh. ID không hợp lệ hoặc 403 thì không hiện thao tác trên workspace cũ. Playwright tải ID 5 từ workspace 1, sau đó thử 6 bị từ chối.
- **07 — Bulk.** Thiếu project_id dẫn đến lưu Global. `useCsvAnalysis.ts` gửi ID hoặc 0, hủy lượt cũ và xóa kết quả khi đổi workspace. `ingestion.py` kiểm tra quyền trước đọc file; CSV dùng Manual hoặc Router, không dùng Auto Apply. Lọc theo source trong `log_scope.py` loại CSV khỏi Monitoring kể cả khi chưa cấu hình nguồn. Kiểm tra request và Mongo thay vì chỉ nhìn nhãn trên màn hình.

### Serving, Registry và nhập liệu

- **01 — version.** Dropdown cũ không đổi endpoint. `InstantAnalysisCard.tsx` hiển thị Production; `useAnalysisActions.ts` không gửi version và hiển thị lỗi. `predictions.py` từ chối version khác bằng 422, lấy model_version từ kết quả thực hoặc model_info.version; `PredictionResultPanel.tsx` và History hiển thị bản đã phục vụ. Khi VIP lỗi, dùng tier cuối chứ không lấy phần tử cuối danh sách tier đã thử.
- **08 — Compare Versions.** `mlops.py` dùng chung nguồn Lifecycle với Model Hub, tìm theo cặp (name, version). Hàm normalized_metrics ưu tiên macro_f1_8; không lấy weighted_f1 thế chỗ. Thiếu số liệu là null, giữ giá trị 0 thật. Khi không cấu hình Lifecycle, đọc MLflow. Không tìm thấy version: 404; nguồn lỗi: 502. Phân biệt với Compare một câu qua ba model, không liên quan việc promote.
- **02 — CSV.** Thiếu kiểm tra cấu trúc làm phát sinh lỗi hoặc đọc nhầm cột. `validate_csv` đọc UTF-8/BOM với csv.reader và kiểm tra dấu nháy, cột, số trường, dòng trống, độ dài. Đọc hết file nhưng chỉ giữ 150 review đầu. Chỉ sau khi file hợp lệ mới gọi model, gom log và ghi sau khi dự đoán xong. Test chứng minh dòng lỗi sau giới hạn vẫn trả 422, số lần gọi model và số log đều bằng 0. Với 151 dòng hợp lệ: total=151, processed=150, skipped=1.
- **10 — Harvester.** `HarvesterCard.tsx`, `HarvestModal.tsx` và StoreHelp thống nhất Google Play / App Store, URL hoặc ID, thị trường US, tối đa 50/100/250/500. `connectors.py` trả X-Review-Count theo số dòng thực, không đếm header. Test nguồn giả lập trả trùng một review: chỉ tải một dòng.
- **11 — Sync.** `workers/crawl.py` dùng project, phiên nguồn, nền tảng, ứng dụng, review ID làm khóa. Đọc metadata mỗi tier cần thiết một lần mỗi job. Chỉ bỏ qua inference nếu dữ liệu và cấu hình khớp, kết quả hợp lệ, trạng thái ok và version khớp. Không biết version thì phân loại lại. Không coi thời gian thu thập mới là thay đổi nội dung. Chỉ cập nhật trường do máy quản lý, không ghi đè correction. Bốn lần Sync test: thêm → bỏ qua → cập nhật rating → cập nhật model = **3** lần gọi model; saved = inserted + updated. Job cũ chỉ hiển thị saved lịch sử.

### Monitoring, History, HITL và giao diện

- **04 — phạm vi.** Trước đây CSV, report và dashboard tự lọc khác nhau. `log_query` kiểm quyền, sau đó kết hợp điều kiện bằng AND. Global = ID 0 hoặc rỗng + nguồn Instant/Bulk; user thường phải khớp username. Workspace History = mọi phiên của đúng ID. Monitoring = đúng ID + source + source_epoch; chưa có nguồn thì không có dữ liệu. `reports.py` và `analytics.py` dùng chung quy tắc. CSV mặc định history; Monitoring gửi scope=monitoring.
- **05 — HTML.** `generate_professional_report` tổng hợp đủ tám lớp, ưu tiên nhãn sửa, tách unclassified, tính tỷ lệ trên tổng review nguồn. Dùng bảng và meter HTML, escape nội dung động, không tải thư viện bên ngoài. Không đoán accuracy. Test đưa chuỗi thẻ script, review đa nhãn và nguồn cũ vào dữ liệu, kiểm tra chuỗi đã escape và tổng khớp. Cần mở file thật offline khi tái kiểm.
- **09 — phân trang.** `get_history` lọc trước, sắp xếp timestamp và _id giảm dần rồi skip/limit. Không có tham số phân trang thì vẫn trả danh sách tương thích (200 dòng); client mới dùng page và page_size 25/50/100, mặc định 50. `useLogPage.ts` dùng chung cho History và HITL. Download All không truyền số trang. Corrections được giữ theo ID qua nhiều trang, xóa khi đổi project/phiên. `feedback.py` kiểm ID trong project và trả 409 khi phiên UI gửi đã cũ. Test 499 dòng trùng timestamp trên dữ liệu cố định có 499 ID khác nhau; đây không phải snapshot nếu đang có ghi mới.
- **12 — mobile.** Các toolbar xuống hàng, modal cuộn dọc, màn hình nhỏ tách ô nhập với nút Extract. Bảng cuộn trong panel; không ẩn thanh cuộn ngang toàn trang. Hai ca mobile trước đây để fixme nay chạy thật. Playwright đo scrollWidth sáu kích thước và thao tác nút; không thay thế kiểm tra bằng mắt trên mọi trình duyệt.

## Chạy lại trong WSL

```bash
cd "/home/administrator/HK2_2025-2026/Đồ án chuyên ngành"
./.mlops-venv/bin/python -m pytest backend/tests -q
npm --prefix frontend run typecheck
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:e2e -- --project=desktop
npm --prefix frontend run test:e2e -- --project=mobile
git diff --check
```

Dùng Node 24.14.1 trong WSL, chạy build trước Playwright vì server thử dùng .next/standalone. Để chạy riêng từng nhóm:

```bash
./.mlops-venv/bin/python -m pytest backend/tests/test_acceptance_fixes.py -v
./.mlops-venv/bin/python -m pytest backend/tests -q -k 'monitor_sessions or prediction or bulk_router or contracts'
npm --prefix frontend run test:e2e -- --project=mobile -g 'logout|expired|URL workspace|History|HITL|Harvester|responsive'
# Chỉ khi có snapshot GitOps nội bộ tương ứng:
export GITOPS_CHECKOUT=data/gitops-20261216
./.mlops-venv/bin/python scripts/lifecycle/test_operator.py
./.mlops-venv/bin/python scripts/lifecycle/test_releases.py
./.mlops-venv/bin/python scripts/gitops/test_harbor.py
```

| Bằng chứng local | Kết quả |
|---|---|
| pytest backend, gồm hợp đồng API và 6 test nghiệm thu mới | 143 passed, 655 warnings (có cảnh báo datetime.utcnow) |
| TypeScript, Next build | exit 0; 14 trang tĩnh |
| Vitest | 19 passed |
| Playwright desktop / mobile | 17 / 17 passed ở từng project, không bỏ qua ca mobile |
| Operator / releases / Harbor | 5 + 2 + 5 passed với snapshot local |
| GCP, model thật, cửa hàng thật, tải thực, CI/CD | Chưa chạy cho bản sửa này |

Playwright dùng API fixture; pytest dùng hạ tầng thử và model giả lập. Các kết quả này không chứng minh phiên bản trên cloud đã thay đổi. Không chạy lệnh release hoặc bật VM để tái hiện test local.

## Danh sách file của đợt sửa (67)

- [backend/api/routes/analytics.py](../../backend/api/routes/analytics.py)
- [backend/api/routes/feedback.py](../../backend/api/routes/feedback.py)
- [backend/api/routes/reports.py](../../backend/api/routes/reports.py)
- [backend/services/analytics.py](../../backend/services/analytics.py)
- [backend/services/connectors.py](../../backend/services/connectors.py)
- [backend/services/feedback.py](../../backend/services/feedback.py)
- [backend/services/ingestion.py](../../backend/services/ingestion.py)
- [backend/services/log_scope.py](../../backend/services/log_scope.py)
- [backend/services/mlops.py](../../backend/services/mlops.py)
- [backend/services/predictions.py](../../backend/services/predictions.py)
- [backend/services/projects.py](../../backend/services/projects.py)
- [backend/services/reports.py](../../backend/services/reports.py)
- [backend/tests/api_contract.json](../../backend/tests/api_contract.json)
- [backend/tests/test_acceptance_fixes.py](../../backend/tests/test_acceptance_fixes.py)
- [backend/tests/test_feedback_integrations.py](../../backend/tests/test_feedback_integrations.py)
- [backend/tests/test_integrations.py](../../backend/tests/test_integrations.py)
- [backend/tests/test_monitor_sessions.py](../../backend/tests/test_monitor_sessions.py)
- [backend/workers/crawl.py](../../backend/workers/crawl.py)
- [frontend/e2e/app.spec.ts](../../frontend/e2e/app.spec.ts)
- [frontend/src/app/globals.css](../../frontend/src/app/globals.css)
- [frontend/src/components/Navbar.tsx](../../frontend/src/components/Navbar.tsx)
- [frontend/src/context/AuthContext.tsx](../../frontend/src/context/AuthContext.tsx)
- [frontend/src/context/ProjectContext.tsx](../../frontend/src/context/ProjectContext.tsx)
- [frontend/src/features/analysis/AnalyzeScreen.tsx](../../frontend/src/features/analysis/AnalyzeScreen.tsx)
- [frontend/src/features/analysis/components/InstantAnalysisCard.tsx](../../frontend/src/features/analysis/components/InstantAnalysisCard.tsx)
- [frontend/src/features/analysis/components/PredictionResultPanel.test.tsx](../../frontend/src/features/analysis/components/PredictionResultPanel.test.tsx)
- [frontend/src/features/analysis/components/PredictionResultPanel.tsx](../../frontend/src/features/analysis/components/PredictionResultPanel.tsx)
- [frontend/src/features/analysis/hooks/useAnalysisActions.test.tsx](../../frontend/src/features/analysis/hooks/useAnalysisActions.test.tsx)
- [frontend/src/features/analysis/hooks/useAnalysisActions.ts](../../frontend/src/features/analysis/hooks/useAnalysisActions.ts)
- [frontend/src/features/analysis/hooks/useAnalysisState.ts](../../frontend/src/features/analysis/hooks/useAnalysisState.ts)
- [frontend/src/features/analysis/hooks/useCsvAnalysis.test.tsx](../../frontend/src/features/analysis/hooks/useCsvAnalysis.test.tsx)
- [frontend/src/features/analysis/hooks/useCsvAnalysis.ts](../../frontend/src/features/analysis/hooks/useCsvAnalysis.ts)
- [frontend/src/features/analytics/components/RatingCharts.tsx](../../frontend/src/features/analytics/components/RatingCharts.tsx)
- [frontend/src/features/analytics/components/TrendSummary.tsx](../../frontend/src/features/analytics/components/TrendSummary.tsx)
- [frontend/src/features/analytics/hooks/useHubMetrics.ts](../../frontend/src/features/analytics/hooks/useHubMetrics.ts)
- [frontend/src/features/connectors/ConnectorsScreen.tsx](../../frontend/src/features/connectors/ConnectorsScreen.tsx)
- [frontend/src/features/connectors/api.ts](../../frontend/src/features/connectors/api.ts)
- [frontend/src/features/connectors/components/HarvesterCard.tsx](../../frontend/src/features/connectors/components/HarvesterCard.tsx)
- [frontend/src/features/connectors/hooks/useConnectors.ts](../../frontend/src/features/connectors/hooks/useConnectors.ts)
- [frontend/src/features/connectors/hooks/useConnectorsActions.ts](../../frontend/src/features/connectors/hooks/useConnectorsActions.ts)
- [frontend/src/features/hub/components/CreateWorkspaceModal.tsx](../../frontend/src/features/hub/components/CreateWorkspaceModal.tsx)
- [frontend/src/features/hub/components/GlobalHubView.tsx](../../frontend/src/features/hub/components/GlobalHubView.tsx)
- [frontend/src/features/hub/components/HarvestModal.tsx](../../frontend/src/features/hub/components/HarvestModal.tsx)
- [frontend/src/features/hub/components/WorkspaceHubView.tsx](../../frontend/src/features/hub/components/WorkspaceHubView.tsx)
- [frontend/src/features/hub/hooks/useHubController.ts](../../frontend/src/features/hub/hooks/useHubController.ts)
- [frontend/src/features/hub/hooks/useHubData.ts](../../frontend/src/features/hub/hooks/useHubData.ts)
- [frontend/src/features/hub/hooks/useHubState.ts](../../frontend/src/features/hub/hooks/useHubState.ts)
- [frontend/src/features/model-management/RegistryScreen.tsx](../../frontend/src/features/model-management/RegistryScreen.tsx)
- [frontend/src/features/model-management/components/GlobalRoutingPanel.tsx](../../frontend/src/features/model-management/components/GlobalRoutingPanel.tsx)
- [frontend/src/features/reports/hooks/useReportsActions.ts](../../frontend/src/features/reports/hooks/useReportsActions.ts)
- [frontend/src/features/reviews/HistoryScreen.tsx](../../frontend/src/features/reviews/HistoryScreen.tsx)
- [frontend/src/features/reviews/api.ts](../../frontend/src/features/reviews/api.ts)
- [frontend/src/features/reviews/components/Pagination.tsx](../../frontend/src/features/reviews/components/Pagination.tsx)
- [frontend/src/features/reviews/components/WorkspaceAuditPanel.tsx](../../frontend/src/features/reviews/components/WorkspaceAuditPanel.tsx)
- [frontend/src/features/reviews/hooks/useHistory.ts](../../frontend/src/features/reviews/hooks/useHistory.ts)
- [frontend/src/features/reviews/hooks/useLogPage.ts](../../frontend/src/features/reviews/hooks/useLogPage.ts)
- [frontend/src/features/reviews/hooks/useReviewsActions.ts](../../frontend/src/features/reviews/hooks/useReviewsActions.ts)
- [frontend/src/features/reviews/hooks/useReviewsState.ts](../../frontend/src/features/reviews/hooks/useReviewsState.ts)
- [frontend/src/features/training/TrainingScreen.tsx](../../frontend/src/features/training/TrainingScreen.tsx)
- [frontend/src/features/workspaces/components/MonitoringToolbar.tsx](../../frontend/src/features/workspaces/components/MonitoringToolbar.tsx)
- [frontend/src/features/workspaces/components/RenameProject.tsx](../../frontend/src/features/workspaces/components/RenameProject.tsx)
- [frontend/src/features/workspaces/components/WorkspaceGrid.tsx](../../frontend/src/features/workspaces/components/WorkspaceGrid.tsx)
- [frontend/src/lib/api/client.ts](../../frontend/src/lib/api/client.ts)
- [frontend/src/types/domain.ts](../../frontend/src/types/domain.ts)
- [scripts/lifecycle/BUGFIX_REPORT_50K.md](../../scripts/lifecycle/BUGFIX_REPORT_50K.md)
- [scripts/lifecycle/DEMO_50K.md](../../scripts/lifecycle/DEMO_50K.md)
- [scripts/lifecycle/NGHIEM_THU_50K.md](../../scripts/lifecycle/NGHIEM_THU_50K.md)
