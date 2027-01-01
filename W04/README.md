# W04 · Chuẩn bị kiểm tra vận hành

Tài liệu cung cấp checklist nhưng chưa có checkpoint chi tiết W04. Đây là bản chuẩn bị, chưa có xác nhận stack được phê duyệt.

| Hạng mục | Bằng chứng hiện tại | Còn cần trước khi duyệt |
|---|---|---|
| Stack và nơi xử lý | Python, Ollama qua loopback, SQLite tại máy | Xác nhận nền tảng, vùng dữ liệu và chính sách lưu trữ |
| Secrets | Local không dùng API key. Không đưa khóa vào prompt, Git hoặc trace | Khi cần xác thực, dùng kho secrets được duyệt, kiểm tra thu hồi và xoay vòng |
| Trace | [Demo](../W03/demo.json) có trace ID, model digest, template hash, thời gian và số token | Phân quyền đọc, retention, log các lần replay, rà soát bảo mật |
| Chi phí | [W02](../W02/results.json) đo token và thời gian. Chế độ đơn trung bình 384,2 token, kép 785,3 token | Xác nhận giá hoặc đo điện năng. Lượt lỗi thiếu usage cần báo riêng. Không suy ra chi phí tiền từ token local |
| Vận hành | [Runbook W03](../W03/README.md) và test offline | Xác nhận owner, SLO, dashboard, cảnh báo drift, diễn tập rollback và duyệt phát hành |

Gate production còn mở. Không triển khai lên dịch vụ bên ngoài.


## Báo cáo vận hành bổ sung
`python -B -m W04.operations` đọc SQLite local, xuất p95 latency, số lượt theo status, token đo được và số lượt thiếu usage. Không quy tiền khi không có giá xác thực. Test trong [G7](../G7/test_dod.py). Không thay thế phê duyệt security/stack.

## local-v2: bằng chứng đã chạy
[Service](../W03/service.py), [E2E JSON](../W03/e2e.json), [Runbook](../W03/README.md). /health và /metrics thực sự chạy trên loopback; /feedback nhận rating theo trace; token xác thực lấy env; STOP và restart persistence được test. Fixture không phải user feedback hoặc neural run. Smoke có invalid/STOP nên không đạt 99% valid; chưa xác nhận production SLO, approved stack, owner, data retention, security review chính thức hoặc dài hạn. Không biến các mục đó thành Đạt.
