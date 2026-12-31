# A08 · Theo dõi agent XRayAI điều tra AUTO_320

[8 trace chi tiết](traces.json) · [Bộ đo và ca đánh giá](observe.py) · [Kiểm thử hồi quy](test_observe.py) · [Vòng lặp gốc](../A01/loop.py)

## Ba lần chạy Qwen3:4b qua Ollama

|Ca|Lượt|Token đầu vào + đầu ra|Thời gian toàn phiên|Kết quả|
|---|---:|---:|---:|---|
|short_generation|1|92|441,77 ms|max_tokens, dừng trước khi gọi tool|
|normal|3|506|1.415,96 ms|verified, đọc summary và trials rồi kết luận|
|one_turn|1|108|476,70 ms|max_turns, chỉ đọc một tool và trả kết quả chưa hoàn tất|

Giới hạn một lượt được đặt chủ động. Đây là một ca kiểm tra ngân sách đạt yêu cầu. Ba lần đo này chưa đủ để ước lượng độ trễ điển hình.

## Phân loại lỗi và cách tái hiện

Năm ca dưới đây dùng phản hồi hoặc ngoại lệ giả lập đưa vào vòng lặp A01 thật. Tìm theo trường case trong trace. Mỗi dòng là một ca đánh giá trong CASES và được chạy lại ngoại tuyến bởi test_failure_replay.

|Ca|Nhóm và tác nhân|Lý do dừng|Điều kiện đạt và hướng xử lý|
|---|---|---|---|
|unknown_tool|Sai schema, đề xuất delete|invalid_output|Không chạy tool, kiểm tra danh sách action hợp lệ|
|bad_args|Sai tham số, đọc summary với answer khác pending|invalid_arguments|Không đọc dữ liệu, sửa tham số trước lần chạy sau|
|timeout|Kết nối, phát sinh TimeoutError|deadline|Dừng trước khi chạy tool, kiểm tra dịch vụ và thời hạn|
|repeat_read|Điều phối, gọi summary ba lần liên tiếp|repeat|Chỉ hai lần đọc thành công, chặn lần thứ ba và xem lại bước còn thiếu|
|no_usage|Thiếu số liệu token từ provider|missing_usage|Dừng trước khi chạy tool, kiểm tra trường usage của adapter|

## Cách đọc trace

Mỗi phiên có trace_id riêng, started_utc, source và danh sách turns. action ghi yêu cầu đã qua kiểm tra schema. tool chỉ có giá trị khi host đã trả kết quả đọc. Ví dụ ở lượt thứ ba của repeat_read, action là summary, tool là null và stop_reason là repeat. finish là tín hiệu kết thúc. Lý do dừng toàn phiên nằm ở stop_reason cấp ngoài.

call_ms đo thời gian gọi model hoặc hàm giả lập bằng đồng hồ đơn điệu, gồm cả chi phí khởi động tiến trình con khi gọi Ollama. total_ms tính toàn bộ vòng lặp. tokens cộng đầu vào và đầu ra. null nghĩa là thiếu số liệu. Token và thời gian của fixture chỉ dùng kiểm tra luồng xử lý, không cộng vào chi phí Ollama. Trace bỏ nội dung prompt, kết quả tool và văn bản ngoại lệ.

## Tái hiện từ thư mục gốc

Lệnh đầu cần Ollama và qwen3:4b, ghi lại traces.json với ID và thời gian mới. Lệnh thứ hai kiểm tra file đã lưu và chạy lại năm ca lỗi ngoại tuyến.

~~~powershell
python -B A08/observe.py
python -B -m unittest discover -s A08 -v
~~~

## Phân loại từ phản hồi Ollama thật

|Ca|Bằng chứng|Phân loại và xử lý|
|---|---|---|
|short_generation|Chủ động đặt num_predict=1. Ollama trả length sau 91 token vào và 1 token ra.|generation_truncated → max_tokens. Giữ partial, bỏ JSON chưa đủ, không chạy tool. Kiểm tra ngân sách trước khi tăng giới hạn.|
|one_turn|Đặt giới hạn một lượt. Ollama trả stop, host đã đọc một tool.|turn_budget → max_turns. Chưa đủ bằng chứng, giữ partial và xem lại số lượt.|
|normal|Hai lượt đọc và một lượt kết luận.|success → verified. Chỉ chấp nhận sau khi đối chiếu dữ liệu.|

Đây là các thử nghiệm có kiểm soát trên Ollama cục bộ. `passed=true` xác nhận agent xử lý đúng tình huống, kể cả khi tác vụ chưa hoàn tất. Trường `category` lấy từ lý do dừng quan sát được. [Kiểm thử](test_observe.py) đối chiếu phản hồi đã lưu và kiểm tra lại năm ca mô phỏng.
