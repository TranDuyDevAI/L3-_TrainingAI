# M02 · Bản giao việc XR-320-01

**Mục tiêu.** Agent kiểm toán độc lập xác định quyết định chọn mô hình AUTO_320 lưu ở A05 có khớp Macro AP và trạng thái nguồn hay không.

**Phạm vi.** Chỉ kiểm tra một snapshot đã lưu. Không chạy training, gọi mạng, sửa trọng số, sửa nguồn hoặc tự giao việc tiếp. Agent con chỉ trả JSON cho điều phối viên, không ghi file.

**Đầu vào.** Đọc từ gốc repo, UTF-8. [A01/snapshot.json](../A01/snapshot.json) là nguồn chuẩn gồm summary và trials. [A05/memory.json](../A05/memory.json) là bản ghi cần kiểm tra. Tính max trên trials, đánh số từ 1, nếu hòa lấy lượt đầu. So sánh AP gốc trước khi làm tròn. Chỉ chọn review_candidate nếu max lớn hơn summary.best_ap, còn lại chọn retain_incumbent. Đối chiếu mọi trường của memory, kể cả run, source, stop, best_epoch, best_ap, max_trial_ap, trial_beats_best (yes/no) và decision.

**Công cụ.** Chỉ dùng Python chuẩn qua PowerShell để đọc JSON, tính toán và băm SHA-256 trên byte gốc của từng file. Dùng .venv/Scripts/python.exe -B. Tối đa ba lệnh, tối đa 30 giây mỗi lệnh.

**Đầu ra.** Trả duy nhất một object JSON không Markdown. Giữ đúng các khóa sau, không bổ sung trường.

- contract_id là XR-320-01, status là verified nếu khớp hết hoặc mismatch nếu có sai khác.
- best_trial (số nguyên), max_trial_ap và best_ap (số gốc), delta_pp bằng (max_trial_ap − best_ap) × 100 làm tròn 6 chữ số sau dấu thập phân.
- decision là kết luận tự tính. mismatches là danh sách tên trường sai trong memory, sắp xếp tăng dần.
- evidence là object với hai khóa A01/snapshot.json và A05/memory.json. Giá trị mỗi khóa là SHA-256 dạng hex thường 64 ký tự.
- Nếu bị chặn, thay toàn bộ đầu ra bằng object chỉ gồm contract_id, status bằng blocked và reason mô tả ngắn.

**Điều kiện dừng.** Trả kết quả một lần ngay khi đối chiếu xong. Dừng với blocked nếu nguồn chuẩn thiếu trường, AP không hữu hạn hoặc ngoài [0,1], trials rỗng, không đọc được file hoặc hết ngân sách. Không tự sửa dữ liệu. Điều phối viên xác minh lại độc lập trước khi nhận kết quả.
