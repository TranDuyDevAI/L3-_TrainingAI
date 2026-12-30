# A04 · Runtime và bộ công cụ cho XRayAI

[Cấu hình](runtime.json) · [Host](runtime.py) · [Log lập kế hoạch](plan.json) · [Log từ chối](denied.json) · [Kiểm thử](test_runtime.py)

## Vì sao tự viết vòng lặp?

XRayAI cần xác minh vì sao AUTO_320 dừng và so sánh Macro AP của các lần thử với mốc tốt nhất. Dùng lại [vòng lặp Python A01](../A01/loop.py) với Qwen3:4b qua Ollama cục bộ giúp giữ nguyên cách kiểm tra bằng chứng và giới hạn 6 lượt, 12.000 token, 180 giây cho mỗi lần chạy. Host kiểm tra cấu hình trước khi chạy. Đổi lại, nhóm phải tự bảo trì xử lý lỗi và kiểm thử quyền. Một harness có sẵn đáng cân nhắc khi cần nhiều nhà cung cấp model hoặc nhiều connector dùng chung cơ chế phê duyệt.

## Bộ tool tối thiểu

|Tool của model|Đầu vào|Đầu ra và lý do cần|
|---|---|---|
|summary|Không tham số|Đọc trạng thái dừng, số vòng không cải thiện, epoch và AP tốt nhất để xác định mốc so sánh.|
|trials|Không tham số|Đọc danh sách AP để host kiểm tra liệu có lần thử nào đạt hoặc vượt mốc.|

Cả hai chỉ đọc [snapshot tổng hợp](../A01/snapshot.json). Model chọn action qua JSON, dùng answer=pending khi đọc. finish là tín hiệu kết thúc để host kiểm tra cả hai nguồn. Model không có tool ghi file, chạy shell, huấn luyện hoặc xóa checkpoint.

## Phân tách quyền

1. Chạy từ gốc repo với Ollama và qwen3:4b bằng `python -B A04/runtime.py`. Chế độ plan mặc định chỉ in JSON ra stdout. Kiểm tra action, target, evidence và result trước khi quyết định.
2. Thử `python -B A04/runtime.py execute` để thấy host từ chối trước khi gọi model, mã thoát 1.
3. Chỉ khi muốn tạo báo cáo, người vận hành thay PLAN_ID bằng mã đã xem rồi chạy `python -B A04/runtime.py execute --approve PLAN_ID`. Host chạy lại bước xác minh, so SHA-256 của nội dung với mã đã duyệt rồi mới tạo A04/auto320_report.json. Đường dẫn cố định, file đã tồn tại sẽ bị từ chối. Mã gắn phê duyệt với nội dung, không xác thực danh tính. Mô hình này giả định người điều khiển CLI đáng tin cậy.

## Minh chứng

Log plan lưu từ stdout của lần chạy thật, đạt verified sau 3 lượt và 506 token. Log execute thiếu phê duyệt ghi nhận approval_required. Các ca ghi thành công, từ chối ghi đè, sai mã, model tự yêu cầu xuất file dùng phản hồi giả lập và thư mục tạm. Chạy lại 7 test bằng `python -B -m unittest discover -s A04 -v`.
