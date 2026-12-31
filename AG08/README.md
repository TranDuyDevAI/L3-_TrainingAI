# AG08 · Ghi nhớ chế độ xem báo cáo theo người dùng

[Tool SQLite](memory.py) · [Log mở lại](evidence.json) · [Test](test_memory.py)

Host gọi `bind(path, user_id)` với đường dẫn riêng và ID nội bộ từ phiên đã xác thực. Chỉ chuyển hàm gọi tool vào phiên của người dùng đó. Ứng dụng gọi chịu trách nhiệm xác thực và bảo vệ file SQLite. Ví dụ dùng hai ID giả lập.

get_view nhận object rỗng. set_view chỉ nhận view bằng summary hoặc trials. Không nhận văn bản tùy ý, token, ID khác hoặc nguồn tự khai. Host tự gắn nguồn cài đặt báo cáo và giờ UTC. SQLite cập nhật cùng khóa người dùng. Hai lần ghi chỉ còn một dòng và mở kết nối mới vẫn đọc được trials.

Chạy `python -B -m AG08.memory` rồi `python -B -m unittest discover -s AG08 -v`. Demo dùng database tạm và dọn sau khi kiểm tra. Khi dùng lâu dài, host truyền đường dẫn cố định ngoài repo.
