# O01 · Điều phối phân tích AUTO_320

[Controller](controller.py) · [Trace từng tuyến](routes.json) · [Đối chứng với một lần gọi](../O03/results.json) · [Giới hạn](../O02/README.md) · [Cách chấm](../O03/README.md)

## Lựa chọn kiến trúc

Yêu cầu đơn có đường đi cố định. Router nhận tên tác vụ và chỉ gọi một worker để tiết kiệm token. Với yêu cầu tổng hợp, host Python lập danh sách hai worker từ [A07](../A07/delegate.py), chia ngữ cảnh rồi gộp các câu trả lời qua bộ chấm. Kết quả vòng trước quyết định worker nào cần sửa. Danh sách worker đóng giúp giới hạn tài nguyên và ngăn điều phối đệ quy. Dùng một worker tại một thời điểm để giới hạn tải lên máy chạy Ollama.

|Tuyến|Worker và dữ liệu|Đầu ra|
|---|---|---|
|status|stop_reader đọc status và stale|reason|
|ranking|trial_ranker đọc số thứ tự và điểm AP đã đổi thang|trial đánh số từ 1|
|review|Cả hai nhận yêu cầu riêng|Hai trường đã kiểm chứng, hoặc phần hợp lệ|
|Khác|Không gọi model|escalate|

Mỗi claim giữ tên worker, câu trả lời và đường dẫn JSON trong dữ liệu đầu vào. Với [snapshot gốc](../A01/snapshot.json), trạng thái là plateau và lượt 3 có Macro AP cao nhất trong ba lần thử. Host không tự điền phần còn thiếu. Khi không có kết quả đáng tin cậy, host trả escalate.

Chạy từ gốc repo với Ollama và qwen3:4b bằng `python -B -m O01.demo`. Dùng `python -B -m O03.evaluate` để chạy tuyến review và đối chứng.
