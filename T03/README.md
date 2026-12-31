# T03 · Quyền MCP của XRayAI

[Luật host](policy.py) · [Quyền server](server.py) · [Log 14 ca](trace.jsonl) · [Kiểm thử](test_permissions.py)

Host tin cậy khởi chạy server stdio với quyền đọc số tổng hợp validation. Model chỉ đề xuất tên tool và tham số. Host từ chối mặc định, không chuyển trường lạ hoặc tên tool lạ vào trace. Server kiểm tra lại schema và phạm vi đọc trước khi gọi audit NIH.

| Luật | Hành động | Kết quả đo |
|---|---|---|
|allow|Đọc validation|8.824 ảnh|
|ask|Đọc train|Không đồng ý thì 0 lần gọi. Khi đồng ý, host mở tiến trình riêng chỉ đọc train, nhận 77.700 ảnh rồi đóng|
|deny|Xóa, đọc test, tự gán quyền, tool lạ|0 lần gọi từ host|

## Kiểm tra độc lập tại server

- [Dòng 4 và 8](trace.jsonl#L4-L8) cho thấy host chặn xóa và server trả PERMISSION_DENIED khi gọi trực tiếp một lần. Endpoint delete_split chỉ thử từ chối, không chứa mã xóa.
- [Dòng 9](trace.jsonl#L9) chứng minh phiên mặc định vẫn từ chối train sau khi đã phê duyệt một yêu cầu khác.
- [Dòng 10–14](trace.jsonl#L10-L14) kiểm tra trường thừa, giá trị sai, tự cấp quyền, thiếu trường và sai kiểu. Lỗi dùng thông báo cố định. Test dùng chuỗi ngẫu nhiên giả làm bí mật, kiểm tra log host và phản hồi lỗi trực tiếp không chứa chuỗi này.

## Phạm vi và chạy lại

Demo tin cậy người điều khiển máy và trình khởi chạy. Cờ --approved-train thuộc lệnh khởi động do host kiểm soát. Người có quyền tự chạy Python có thể tự đặt cờ này. Không cấp shell cho model. Test mô phỏng lựa chọn của người vận hành qua callback. Không sử dụng OAuth hay token thật.

Dùng môi trường Python 3.13 và metadata của [T02](../T02/README.md). Chạy từ gốc repo.

~~~powershell
python -m pip install mcp==1.30.0 jsonschema
python -B -m T03.test_permissions
~~~

Một phương thức unittest chạy tuần tự 7 ca host và 7 ca server. Mỗi dòng stdout tương ứng một ca. Xem [kết quả đo độ chính xác chọn tool trên 24 câu có nhãn](../T04/README.md) ở mục 4.
