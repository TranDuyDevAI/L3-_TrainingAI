# O02 · Ngân sách và phục hồi lỗi

**[Code retry và ngân sách](budget.py) · [Log lỗi Ollama và phục hồi](demo.json) · [Test O02](test_budget.py)**

## Kiểm tra với Ollama cục bộ

[Demo](demo.py) dùng snapshot AUTO_320 của A01. Chỉ worker xếp hạng gặp lỗi, kết quả đã kiểm chứng của stop_reader được giữ lại.

|Ca|Nguồn lỗi|Xử lý|
|---|---|---|
|[Model không tồn tại](demo.json#L6)|Ollama trả HTTP 404 thật khi yêu cầu o02-missing-demo:latest|permanent, 0 retry, partial và giữ plateau|
|[Timeout rồi phục hồi](demo.json#L104)|Chủ động phát sinh TimeoutError trước lần gọi xếp hạng đầu tiên|transient, chờ khoảng 225 ms trong log, thử lại đúng một lần qua Qwen3:4b và trả verified với lượt 3|
|[Hết lượt gọi](demo.json#L219)|Giảm steps xuống 1|Không gọi worker thứ hai, partial với plateau và lỗi steps_budget|

Trong budget.events, attempt là lần gọi trong cùng một yêu cầu. Host kiểm tra ngân sách trước khi chờ và trước khi gọi lại. Chỉ đếm retry khi thực sự gọi. Chỉ ba tác vụ suy luận stop_reader, trial_ranker và single được phép. Các yêu cầu khác bị chặn trước khi chạy. Không lặp lại thao tác ghi file hoặc thay đổi checkpoint. Một lần suy luận lại vẫn tốn tài nguyên.

Chạy từ gốc repo bằng `python -B -m O02.demo` để cập nhật log với Ollama cục bộ và qwen3:4b. Dùng `python -B -m unittest discover -s O02 -v` để kiểm tra ngoại tuyến.

## Cấu hình và mô phỏng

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


Bổ sung giới hạn cứng tối đa 3 lần gọi trên mỗi worker kể cả retry và revision, ngoài các giới hạn tổng phiên; xem [test G6](../G6/test_dod.py).
