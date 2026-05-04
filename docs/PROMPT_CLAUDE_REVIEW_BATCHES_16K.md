# Prompt Claude review batches 16k

Copy prompt ben duoi vao Claude Code va thay:

- `<BATCH_INPUT>` bang duong dan batch CSV can review
- `<BATCH_OUTPUT>` bang duong dan file output Claude se ghi ra

Vi du:

- input: `annotations/claude_review_batches_16k/batch_001.csv`
- output: `annotations/claude_review_batches_16k_reviewed/batch_001_reviewed.csv`

## Prompt

```text
Bạn đang làm việc trong project:
/home/administrator/HK2_2025-2026/Đồ án chuyên ngành

Nhiệm vụ của bạn là review 1 batch dữ liệu needs_review và ghi kết quả ra file mới để dùng cho bước merge sau này.

Trước khi làm, hãy đọc 2 file guideline:
- /home/administrator/HK2_2025-2026/Đồ án chuyên ngành/docs/annotation_guideline.md
- /home/administrator/HK2_2025-2026/Đồ án chuyên ngành/docs/labels.md

Sau đó đọc file batch input:
- /home/administrator/HK2_2025-2026/Đồ án chuyên ngành/<BATCH_INPUT>

Yêu cầu:
1. Giữ nguyên toàn bộ số dòng.
2. Không đổi `id` hoặc `review_id`.
3. Chỉ điền/cập nhật 4 cột:
   - manual_sentiment
   - manual_user_need
   - review_decision
   - reviewer_note
4. Ghi kết quả ra file mới:
   - /home/administrator/HK2_2025-2026/Đồ án chuyên ngành/<BATCH_OUTPUT>
5. Không ghi đè file input.

Quy tắc nhãn:

Sentiment:
- positive: hài lòng, khen ngợi, trải nghiệm tốt
- negative: phàn nàn, bức xúc, chê, thất vọng
- neutral: hỏi thông tin, mô tả trung tính, không có cảm xúc rõ

User need:
- feature_request: đề xuất thêm/cải tiến tính năng
- bug_report: lỗi kỹ thuật, crash, treo, lỗi chức năng, không dùng được
- support_need: hỏi cách làm, xin trợ giúp, cần hướng dẫn
- service_complaint: phàn nàn về CSKH, quy trình, hoàn tiền, giao nhận, chính sách, vận hành
- other: không đủ thông tin hoặc không có nhu cầu hành động cụ thể

Ưu tiên:
- nếu có lỗi hệ thống rõ ràng thì ưu tiên `bug_report` hơn `service_complaint`
- nếu comment quá mơ hồ thì ưu tiên `other`
- nếu comment có nhiều ý thì chọn `user_need` nổi bật nhất để hành động
- `sentiment` là cảm xúc tổng thể

Quy tắc review_decision:
- keep: giữ lại để train
- drop: spam, rác, vô nghĩa, không liên quan
- unsure: vẫn chưa chắc sau khi đọc

Quy tắc reviewer_note:
- ghi ngắn gọn khi cần
- nếu đổi nhãn so với heuristic thì ghi ngắn lý do
- nếu drop thì ghi lý do ngắn như `spam`, `too vague`, `irrelevant`
- nếu nhãn rõ ràng thì có thể để trống

Yêu cầu chất lượng:
- review toàn bộ batch
- không bỏ sót dòng nào
- đảm bảo mỗi dòng có `review_decision`
- nếu `review_decision=keep` thì phải có `manual_sentiment` và `manual_user_need`
- nếu `review_decision=drop` thì có thể để trống `manual_sentiment` và `manual_user_need`

Khi xong, chỉ báo ngắn:
- đã đọc những file nào
- đã ghi output vào đâu
- số dòng keep / drop / unsure
```
