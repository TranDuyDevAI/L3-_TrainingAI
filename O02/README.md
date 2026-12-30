# O02 · Ngân sách và phục hồi lỗi

[Bộ giới hạn](budget.py) · [Kịch bản mô phỏng](failures.py) · [Trace 8 ca](failures.json) · [Điều phối](../O01/controller.py)

Mỗi phiên chia sẻ một Budget. Tối đa 60 giây, 20 giây mỗi lời gọi, 6 lần gọi kể cả sửa và thử lại, 6.000 token, 7.200 đơn vị chi phí, 2 worker và 1 lời gọi đồng thời. Mỗi token vào tính 1 đơn vị, token ra tính 2. Đây là thước đo nội bộ cho Ollama, chưa đo điện hoặc chi phí tiền thật.

Host dự phòng số byte prompt cộng 128 và 64 token sinh. Sau khi nhận usage, host tính lại theo số thực. Thiếu usage thì giữ dự phòng. Dự phòng là ước tính và host kiểm tra lại khi nhận kết quả. Thời hạn tiến trình con giới hạn thời gian chờ của host, không đảm bảo server hủy ngay suy luận đang chạy.

Chỉ Budget.call thử lại yêu cầu suy luận chỉ đọc. Tối đa 1 lần thử lại cho cả phiên (1/6 số lượt tối đa). Timeout, 429 và 5xx gồm 529 áp dụng backoff lũy thừa kèm jitter, tôn trọng Retry-After. Không thử lại lỗi 400/401/403/404. Không có tool ghi hoặc xóa trong luồng này. Hai lỗi tạm thời liên tiếp mở circuit trong 30 giây. Sau đó cho phép thử một lần, thành công thì đóng. Muốn chia sẻ lịch sử lỗi giữa phiên phải truyền cùng đối tượng Breakers như trong failures.py.

|Ca mô phỏng|Kết quả|
|---|---|
|timeout_then_ok|Thử lại một lần, verified|
|permanent|403, không thử lại, partial|
|retry_after_too_long|429 yêu cầu đợi 120 giây, partial ngay|
|overloaded|529 rồi 503, hết lượt thử lại, partial|
|open_circuit|Bỏ qua worker lỗi, giữ trạng thái đọc được|
|partial_budget|Hết lượt sau một worker, partial|
|corrected|Sửa câu trả lời sai, điểm tăng từ 37,5 lên 100|
|no_progress|Điểm không tăng, dừng sau vòng 2|

Từ gốc repo chạy `python -B -m O02.failures`. Dữ liệu mô phỏng chỉ kiểm tra điều khiển luồng, không dùng để tính chi phí Qwen3.
