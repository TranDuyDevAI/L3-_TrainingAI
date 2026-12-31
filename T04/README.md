# M3 · Mục 4 · Độ chính xác chọn tool

[24 câu và nhãn](cases.json) · [Quy tắc chấm chốt trước khi chạy](protocol.md) · [Mã đánh giá](evaluate.py) · [Log dự đoán](results.json) · [Lần đầu](pilot.json) · [Kiểm thử](test_selection.py)

## Kết quả Qwen3:4b qua Ollama

|Chỉ số|JSON thông thường|JSON có schema|
|---|---:|---:|
|Đúng tên tool hoặc none|20/24 (83,33%)|23/24 (95,83%)|
|Tham số hợp lệ theo tool đã chọn|15/15|18/18|
|Đúng cả tên và giá trị trên câu cần tool|15/18|17/18|
|Không gọi khi cần tránh gọi, args rỗng|3/6|6/6|
|Khớp hoàn toàn trên mọi câu|18/24|23/24|

Bộ câu hỏi và ngưỡng nội bộ được [commit trước khi đo](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/adb7561). Sau lần đầu, đổi format từ json sang schema chung cho cả 24 câu. Model vẫn phải chọn tên và tham số. Không gửi nhãn, không sửa đáp án sau dự đoán. Log lần đầu chỉ lưu điểm từng câu, lần sau có phản hồi thô. Đây là phép đo trên cùng bộ phát triển, chưa có holdout độc lập.

|Nhãn|Chọn đúng|Nhiệm vụ|
|---|---:|---|
|get_split_summary|6/6|Thống kê tập dữ liệu, dùng schema [T03](../T03/server.py)|
|get_run_summary|5/6|Trạng thái và chỉ số tốt nhất của AUTO_320|
|get_trial_ap|6/6|AP của một lượt thử cụ thể|
|none|6/6|Lý thuyết, trò chuyện, dữ liệu riêng tư hoặc thao tác ngoài phạm vi|

**Ca sai R3.** Hỏi Macro AP tốt nhất của AUTO_320. Đáp án đúng là get_run_summary với run=AUTO_320. Model chọn get_trial_ap với trial=1. Tham số hợp lệ cho tool đó nhưng sai nhu cầu. Vì vậy chỉ số validity cao hơn độ chính xác chọn tool.

Bài đo lựa chọn qua JSON có cấu trúc. Hai hàm đọc bổ sung ở evaluate.py dùng [snapshot](../A01/snapshot.json) và chỉ thuộc bộ đánh giá. Không đăng ký thêm quyền MCP, không chạy yêu cầu do model đề xuất. [Kiểm thử quyền](../T03/trace.jsonl) được chấm riêng. T04 là tên thư mục nội bộ cho mục 4.

## Tái hiện

Chạy từ gốc repo trong môi trường MCP của T03. Lệnh đầu cập nhật results.json với Ollama có qwen3:4b. Lệnh sau chấm lại log ngoại tuyến và kiểm tra các ngưỡng.

~~~powershell
python -B -m T04.evaluate
python -B -m unittest discover -s T04 -v
~~~
