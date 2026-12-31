# AG05 · Ngân sách ngữ cảnh AUTO_320

[Code](context.py) · [Đo bằng Qwen3:4b](usage.json) · [Kiểm thử](test_context.py)

Phiên hai bước dùng snapshot A01 và ba lịch sử đã lưu từ A03. Bước đầu đọc trạng thái dừng. Trước bước so sánh AP, host cộng số token đầu vào và đầu ra do Ollama báo. Từ 768/1.024 token (75%), host loại toàn bộ sự kiện cũ và giữ bằng chứng hiện tại. Nếu phần bắt buộc sau thu gọn quá lớn theo ước lượng bảo thủ bằng byte, dừng trước khi gửi. Giới hạn đầu ra mỗi lần là 48 token. Bài này dùng bộ dữ liệu cố định, không ước lượng kích thước log tùy ý trước lượt đầu.

|Lượt|Token vào|Token ra|Kết quả|
|---|---:|---:|---|
|Đọc trạng thái|800|13|plateau|
|So sánh AP sau khi dọn|188|10|no|
|Đối chứng cùng câu hỏi AP, giữ lịch sử|807|10|no|

813 token đã dùng kích hoạt thu gọn. Cùng câu hỏi giảm 619 token đầu vào (76,7%). Host kiểm tra đáp án bằng dữ liệu nguồn. Lượt đối chứng chỉ phục vụ đo lường. Chỉ dẫn hệ thống và mô tả hai tool chỉ đọc đứng đầu chuỗi prompt với cùng SHA-256 để hỗ trợ cache. Chưa đo cache hit.

Từ gốc repo chạy `python -B -m AG05.context` với Ollama để cập nhật log, sau đó `python -B -m unittest AG05.test_context -v` để kiểm tra.
