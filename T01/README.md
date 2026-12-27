# T01 · Tool schema cho dữ liệu XRayAI

[Định nghĩa tool và host](host.py) · [Log thành công và lỗi](calls.json) · [Demo Ollama](demo.py) · [Kiểm thử](test_host.py)

## Vòng phản hồi theo roadmap M3

[Code vòng gọi](cycle.py) · [Log hai lần chạy thật](cycle.json) · [Kiểm thử vòng lặp](test_cycle.py)

Chạy `python -B T01/cycle.py` sau khi chuẩn bị metadata và Ollama như bên dưới. Đây là hai lượt tra cứu validation cố định, dùng JSON Schema qua format của Ollama. Host quản lý vòng lặp và gửi observation về model dưới dạng dữ liệu. Demo không dùng stop_reason hay tool_choice riêng của nhà cung cấp.

| Lượt | Đề xuất và phản hồi | Đối chiếu cuối |
|---|---|---|
| Bình thường | Qwen3 đề xuất validation, host kiểm tra rồi chạy | Model đọc đúng 8.824 ảnh và 0 bệnh nhân trùng |
| Có lỗi chủ động | Test đưa val vào host. Host trả INVALID_ARGUMENTS, Qwen3 đọc lỗi và đổi thành validation | Kết quả khớp cả ba trường sau một lần sửa |

Mỗi lượt chỉ có tối đa hai đề xuất. Chỉ cho sửa lỗi JSON, tên hoặc tham số một lần. Lỗi đọc metadata làm host dừng. Nếu model trả sai số liệu, host loại câu trả lời và giữ kết quả của tool. Không chuyển dữ liệu định danh cho model.

11/11 kiểm thử offline đạt, gồm 6 nhóm kiểm tra host và 5 nhóm vòng phản hồi. Đây là T01 với một tool chỉ đọc. Chưa đánh giá lựa chọn giữa nhiều tool, phân quyền MCP hay chính sách thử lại lỗi mạng của toàn M3.

## Model đề xuất, host quyết định

Qwen3 4B nhận tên, mô tả và schema của get_split_summary qua Ollama. Demo yêu cầu model đề xuất một đối tượng JSON bằng format. Host xác thực lại độc lập trước khi gọi [audit NIH](../audit_nih.py). Model chỉ chọn tên tập, không chọn đường dẫn, lệnh shell hay hàm Python. Tool chỉ trả thống kê tổng hợp, không cho phép chạy training.

Host giới hạn 2.048 byte, từ chối khóa trùng, chỉ nhận name và arguments. Tham số split bắt buộc là chuỗi train, validation hoặc test. Cấm trường thừa ở cả hai cấp. global_patient_overlap đếm bệnh nhân xuất hiện ở nhiều tập trên toàn bộ phép chia. Số ảnh dựa vào metadata, không chứng nhận file ảnh đã giải mã được.

## Hai lời gọi độc lập của demo.py

| Nguồn | split | is_error | Kết quả |
|---|---|---|---|
| Ca âm chủ động gửi thẳng cho host | val | true | INVALID_ARGUMENTS, gợi ý đổi val thành validation, không gọi audit |
| Qwen3 qua Ollama | validation | false | 8.824 ảnh, 0 bệnh nhân trùng giữa các tập |

Đây là hai lời gọi độc lập. Ca âm kiểm tra host khi đầu vào vượt qua lớp ràng buộc phía model. Lần thử native tool_calls ban đầu không trả đúng một lời gọi nên dừng. Log nộp bài sử dụng đề xuất JSON theo schema. Nếu nguồn dữ liệu lỗi, host trả AUDIT_FAILED và yêu cầu kiểm tra metadata thay vì tiết lộ đường dẫn nội bộ.

## Đánh giá

- 6/6 nhóm unittest đạt. Mock xác nhận 20 đầu vào sai không chạm hàm audit. Các nhóm còn lại kiểm tra hợp đồng tool, ba split, dữ liệu bất thường, lỗi I/O và sửa tham số rồi gọi lại.
- Kiểm tra tích hợp với metadata thực cho 77.700 ảnh train, 8.824 validation, 25.596 test. Không có bệnh nhân chung giữa các tập.
- Kiểm tra dữ liệu ngoài tool trên máy phát triển cho 112.120 tên PNG khớp metadata, không thiếu, thừa hoặc trùng. Pillow giải mã được 120 ảnh chọn ngẫu nhiên với seed 42, mỗi thư mục 10 ảnh. Trong đó 117 ảnh xám và 3 RGBA, đều 1024 × 1024. Cần chuẩn hóa kênh khi tạo batch. Chưa kiểm tra toàn bộ nội dung ảnh.

## Chạy lại từ thư mục gốc

```powershell
python -m pip install jsonschema==4.26.0
python -B -m unittest discover -s T01 -v
```

Unit test không cần ảnh, metadata hoặc Ollama. Để chạy demo, đặt Data_Entry_2017.csv, train_val_list.txt và test_list.txt từ [NIH Chest X-rays](https://www.kaggle.com/datasets/nih-chest-xrays/data) trong data/ và bật Ollama với qwen3:4b.

```powershell
python -B T01/demo.py
```

Demo cập nhật calls.json sau khi cả hai ca cho kết quả mong đợi.
