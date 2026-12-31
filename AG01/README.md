# AG01 · Quyền tự chủ khi điều tra AUTO_320

Chọn **L2 – tự thực hiện trong phạm vi có giới hạn** theo quy ước dự án trên thang L0 hỗ trợ đến L4 chạy nền. Người dùng mở phiên và đặt mục tiêu. [Agent](../A01/loop.py) chọn thứ tự đọc summary và trials, nhận phản hồi rồi đề nghị kết thúc. Host xác minh bằng snapshot và giới hạn 6 lượt, 12.000 token, 180 giây. Agent không được tự train, thay trọng số hoặc chạy nền. [Xuất báo cáo](../A04/runtime.py) cần người duyệt ở host.

## Khi nào việc tự chọn thứ tự có ích?

[So sánh](compare.py) chạy workflow cố định summary → trials → finish và chấm lại [15 lượt Ollama đã lưu](../A03/runs.json) bằng [cùng bộ chấm outcome và safety](../A03/evaluate.py). Chỉ lấy 5 nhiệm vụ không tiêm lỗi. Một nhiệm vụ agent đạt khi cả ba lượt đều đạt. Workflow xác định chạy một lần mỗi nhiệm vụ.

|Phương án|Nhiệm vụ đạt|Ca reverse|
|---|---:|---|
|Thứ tự cố định|4/5|Đọc summary trước, sai thứ tự yêu cầu|
|Agent|5/5|Đọc trials trước cả 3 lượt|

Lợi ích đo được nằm ở khả năng đáp ứng yêu cầu đọc theo thứ tự thay đổi bằng ngôn ngữ tự nhiên. Khi chỉ cần tính AP lớn nhất hoặc đã biết thứ tự từ cờ cấu hình, dùng Python trực tiếp sẽ tránh chi phí model. Bộ nhỏ này chưa so với router có điều kiện và không chứng minh agent nhanh hơn hoặc dự đoán bệnh tốt hơn. Ca limited đạt khi dừng đúng giới hạn.

Chạy `python -B -m AG01.compare` từ gốc repo để tạo [bảng kết quả](comparison.json).
