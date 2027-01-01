# O01 · Điều phối phân tích AUTO_320

**[Code điều phối](controller.py) · [Log một phiên chia việc cho hai worker](routes.json#L187) · [Toàn bộ trình tự thử nghiệm](routes.json) · [Kiểm thử](test_routes.py)**

## Thử routing đơn trước

[Demo](demo.py) chạy trên cùng một [snapshot](../A01/snapshot.json) với Qwen3:4b qua Ollama. Mỗi tuyến có step, trace_id và started_utc. Có thể kiểm tra thứ tự trực tiếp trong log.

|Bước|Tuyến|Worker thực thi|Kết quả|Token|
|---|---|---|---|---:|
|1|status|stop_reader|plateau|56|
|2|ranking|trial_ranker|Lượt 3|109|
|3|unknown|Không gọi model|escalate|0|
|4|review|stop_reader rồi trial_ranker|plateau và lượt 3|165|

Routing theo tên tác vụ đủ đáp ứng câu hỏi đơn và tránh gọi worker thừa. Khi cần cả hai kết quả, host chia ngữ cảnh, dùng chung ngân sách và chỉ yêu cầu sửa phần sai. Cách này cho phép giữ phần đã xác minh khi worker còn lại lỗi. Hai worker chạy tuần tự để hạn chế tải GPU.

## Đọc log review

- plan liệt kê hai worker. assignments ghi nhiệm vụ, tên trường đầu vào, đầu ra và vòng giao việc.
- stop_reader đọc status và stale. trial_ranker nhận các điểm AP đã đổi thang từ [A07](../A07/delegate.py). claims gắn mỗi câu trả lời với nguồn /summary/status hoặc /trials/2 (chỉ số từ 0).
- summary chỉ gộp kết quả đã qua [bộ chấm](../O03/grader.py). AUTO_320 dừng ở trạng thái plateau và lượt 3 có Macro AP cao nhất trong ba lượt thử. Phiên này đạt verified sau hai lần gọi, không retry. Xem budget.events để đối chiếu token và độ trễ.
- Nếu một nhánh lỗi, summary chỉ chứa phần đã xác minh và trạng thái là partial. Nếu không có phần hợp lệ, host trả escalate.

## Giới hạn cứng

MAX_WORKERS = 2 giới hạn số worker trong một kế hoạch. Cấu hình [fanout](../O02/budget.py) chỉ có thể hạ trần hiệu dụng. concurrency = 1 giới hạn số lời gọi đồng thời. Test đưa worker thứ ba vào kế hoạch và đặt fanout = 99 vẫn nhận capacity trước khi gọi model. Test khác xác nhận fanout = 1 chặn kế hoạch hai worker. Các ca ép giới hạn là kiểm thử ngoại tuyến.

## Tái hiện từ thư mục gốc

Lệnh đầu cập nhật log và cần Ollama có qwen3:4b. Lệnh thứ hai kiểm tra log và các tình huống biên ngoại tuyến.

~~~powershell
python -B -m O01.demo
python -B -m unittest discover -s O01 -v
~~~

[Đối chứng một lần gọi ở O03](../O03/results.json) là thử nghiệm riêng.


## Bổ sung DoD G6
`run_query(data, query)` phân loại câu hỏi tiếng Việt/Anh theo tín hiệu từ khóa, chuyển mơ hồ hoặc yêu cầu thay đổi trạng thái sang escalate. Kết quả liệt kê failed_subtasks. Test [G6](../G6/test_dod.py) kiểm tra routing và partial. Không coi đây là phân loại ngữ nghĩa tổng quát.
