# T03 · Quyền MCP của XRayAI

[Luật host](policy.py) · [Quyền server](server.py) · [Log từ chối và cho phép](trace.jsonl) · [Kiểm thử](test_permissions.py)

Connector stdio cục bộ chỉ có scope summary:read. Server cho đọc thống kê train và validation. Host áp dụng thêm bước hỏi người vận hành khi đọc train. Đây là quy tắc minh họa của dự án. Test mô phỏng quyết định bằng callback độc lập với model, mặc định từ chối. Client gọi thẳng server vẫn có quyền đọc hai thống kê này. Endpoint delete_split chỉ dùng để kiểm thử từ chối và không chứa thao tác xóa.

| Dòng log | Tình huống | Kết quả | Số lần gửi MCP |
|---|---|---|---|
|1|Đọc validation|allow|1|
|2|Đọc train, không đồng ý|ask, chặn|0|
|3|Đọc train, đồng ý|ask, cho đọc|1|
|4|Yêu cầu xóa qua host|deny|0|
|5|Model tự thêm approved và token giả|deny|0|
|6|Đọc test ngoài phạm vi|deny|0|
|7|Tên tool lạ chứa chuỗi giả|deny|0|
|8|Gọi xóa trực tiếp trên server|PERMISSION_DENIED, không thử lại|1|

Rủi ro gồm model tự cấp quyền, client bỏ qua host và rò rỉ tham số qua log. Host mặc định từ chối ngoài danh sách cho phép. Trace chỉ ghi trường đã chọn và tên tool đã chuẩn hóa. Test tạo chuỗi ngẫu nhiên rồi kiểm tra chuỗi đó không lọt vào log host. Demo không dùng credential thật hoặc OAuth.

Chạy từ gốc repo với môi trường và metadata của [T02](../T02/README.md) bằng lệnh `python -B -m T03.test_permissions`. Kết quả 8/8 ca đạt. Đây là kiểm thử quyền với đầu vào cố định, chưa đo độ chính xác chọn tool của model trên tập có nhãn.
