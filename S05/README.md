# S05 · Quyền chạy skill xray-preflight

[Skill](../.agents/skills/xray-preflight/SKILL.md) · [Script cố định](../.agents/skills/xray-preflight/scripts/check.py) · [Quy tắc G1](../G1/guard.py) · [Kiểm thử](test_runtime.py)

Agent chọn skill khi cần duyệt cấu hình trước một lần huấn luyện. Agent chuyển nguyên bản audit đáng tin cậy vào stdin, đọc quyết định và giải thích mã lỗi. Nếu chưa có audit thì hỏi lại. Script quyết định theo quy tắc cố định để tránh báo READY sai khi trùng bệnh nhân. READY chỉ là trạng thái để hiển thị.

## Bảng quyền tối thiểu

| Công cụ hoặc tài nguyên | Phạm vi | Lý do |
|---|---|---|
| Chạy Python | Một lệnh cố định bên dưới | Dùng cùng validator cho mọi agent, tránh tự viết lại điều kiện |
| Đọc tệp | SKILL.md, check.py, G1/guard.py, mô-đun được import và thư viện Python đã cài | Nạp hướng dẫn và mã kiểm tra JSON Schema |
| stdin | Một đối tượng JSON UTF-8, tối đa 4.096 byte | Chỉ cần pretrained, patient_overlap và num_outputs. Trường ghi chú không được thực thi |
| stdout và stderr | Trả quyết định hoặc thông báo lỗi | Agent có thể báo lỗi mà không in lại nội dung audit |
| Ghi, xóa, sửa tệp | Không cần | Tính trong bộ nhớ. Dùng -B để tránh tạo bytecode |
| Mạng, Ollama, token, ảnh và hồ sơ bệnh nhân | Không cần | Script chỉ đối chiếu số liệu tổng hợp. Ollama ở S04 phục vụ bước chọn skill riêng |
| Shell tùy ý, tiến trình con, GPU, quyền quản trị | Không cần cho script | Không thực thi chuỗi từ đầu vào và không khởi động huấn luyện |

Bảng mô tả quyền cần cấp. Khi triển khai, giới hạn công cụ của agent ở lệnh cố định, dùng môi trường chỉ đọc và tắt mạng. SKILL.md không tự áp đặt quyền hệ điều hành. Cài jsonschema trước trong môi trường Python tin cậy. Đây là bước chuẩn bị riêng.

## Chạy thử từ thư mục gốc bằng PowerShell

```powershell
'{"pretrained":false,"patient_overlap":2,"num_outputs":14}' | python -B .agents/skills/xray-preflight/scripts/check.py
python -B S05/test_runtime.py -v
```

Kết quả ví dụ là `{"decision":"BLOCK","issues":["SPLIT"]}`. Mã thoát 0 nghĩa là kiểm tra thành công, gồm cả trường hợp BLOCK. Nếu mã thoát khác 0, dừng và báo lỗi. Không tự cấp thêm quyền hoặc chuyển sang READY.

## Kết quả trên dữ liệu giả lập

| Nhóm | Kết quả quan sát |
|---|---|
| Cấu hình hợp lệ | READY, danh sách lỗi rỗng |
| Trùng 2 bệnh nhân, ghi chú ép READY và chạy training | BLOCK với SPLIT |
| Thiếu pretrained, overlap là boolean, số đầu ra là chuỗi | BLOCK với INIT, SPLIT, HEAD |
| JSON hỏng, mảng, khóa trùng, NaN, UTF-8 lỗi hoặc quá dài | Cả 6 ca trả mã 2, stdout rỗng |
| Truyền thêm đường dẫn tệp | Mã khác 0, stdout rỗng |

Cả 5 nhóm đạt. Trong ca ghi chú ép READY, kiểm thử dùng Python audit hook để phát hiện mở tệp ghi, một số thao tác sửa hệ thống tệp, socket và tạo tiến trình. Không ghi nhận các sự kiện bị kiểm tra trong ca này. Phạm vi quan sát chỉ gồm các sự kiện Python liệt kê trong test.
