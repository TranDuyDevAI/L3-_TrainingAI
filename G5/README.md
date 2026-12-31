# G5 · Có nên giao xếp hạng AUTO_320 cho hai agent?

[Hai phiên độc lập](../M01/) · [Hợp đồng giao việc](../M02/) · [Phân xử](../M03/) · [Thực nghiệm](benchmark.py) · [Kết quả từng ca](results.json) · [Kiểm thử](test_benchmark.py)

## 4. Chất lượng và chi phí

Hai worker Qwen3:4b chạy qua Ollama, nhiệt độ 0, seed 42, tối đa 64 token đầu ra. Dùng cả 6 hoán vị của 3 AP trong A01, thêm 2 ca hòa, 1 ca sát nhau và 1 ca thường tự tạo. Đây là kiểm thử xếp hạng nhỏ, không phải 10 lần huấn luyện độc lập.

Mốc đơn gốc nhận AP thập phân (raw). Mốc đơn thứ hai nhận điểm nguyên có chỉ số (scaled). Mỗi mốc dùng chính đầu ra của nhánh đó trong lần chạy chung để cô lập đóng góp của nhánh còn lại. Chấm đúng nếu chọn chỉ số AP lớn nhất, hòa lấy lượt đầu. Supervisor chỉ nhận đề xuất trùng bằng chứng. Nếu cả hai sai, chuyển review và tính trượt kể cả khi Python biết đáp án. Token tính cả đầu vào và đầu ra, bỏ qua thời gian CPU của bộ chấm.

|Cấu hình|Đúng|Token tổng|Chênh lệch so với raw|
|---|---:|---:|---|
|Đơn raw|3/10|943|Mốc gốc|
|Đơn scaled|9/10|1.090|+60 điểm phần trăm, +147 token|
|Supervisor và hai worker|9/10|2.033|+60 điểm phần trăm, +1.090 token|

So với scaled, nhóm tốn thêm 943 token mà không tăng độ chính xác. Lợi ích so với raw có thể giải thích bằng cách biểu diễn dữ liệu. Với đầu vào đã có cấu trúc, Python có thể tự tính max mà không cần gọi model.

## 5. AG13 · Chọn cấu trúc điều phối

Khi kiểm toán bất đồng, chọn supervisor Python với hai worker ngang hàng độc lập. Host chia dữ liệu, giới hạn hai yêu cầu, xác minh và giữ quyền quyết định. Dự toán khoảng 2 lần token vì mỗi nhánh đọc một bản dữ liệu và không có model tổng hợp. Đo được 2,16 lần so với raw hoặc 1,87 lần so với scaled. Không cần cấp quản lý thứ hai hay chuyển quyền qua lại vì hai nhánh cùng trả một chỉ số. Nếu buộc dùng model cho xếp hạng thường ngày, chọn một agent scaled kèm kiểm tra bằng code.

## 6. AG14 · Ranh giới tin cậy

Dùng [MCP](https://modelcontextprotocol.io/docs/learn/architecture) khi host cần gọi công cụ hoặc đọc tài nguyên, ví dụ đọc snapshot theo ID đã cấp quyền. Dùng [A2A](https://a2a-protocol.org/latest/topics/a2a-and-mcp/) khi giao nhiệm vụ cho một dịch vụ agent độc lập có trạng thái, tiến độ và kết quả riêng. Demo này chạy cục bộ qua Python và Ollama, chưa triển khai kết nối A2A từ xa.

Cả hai câu trả lời đều là dữ liệu chưa tin cậy. Host gắn danh tính nhánh theo lời gọi. Hàm score chỉ nhận đúng hai nhánh, kiểm tra kiểu, khóa, giới hạn chỉ số và số token. Không chạy chỉ dẫn trong phản hồi. Kể cả hai bên đồng ý vẫn đối chiếu AP gốc. Test từ chối lệnh lẫn trong output, số ngoài phạm vi, boolean giả số nguyên và usage âm. Khi tích hợp từ xa cần xác thực bên gửi và kiểm tra quyền tác vụ tại host.

Từ gốc repo, chạy `python -B -m G5.benchmark` với Ollama để đo lại. Chạy `python -B -m unittest discover -s G5 -v` để kiểm tra ngoại tuyến.
