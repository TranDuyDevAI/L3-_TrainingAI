# AG09 · Chạy tiếp báo cáo AUTO_320

[Code](resume.py) · [Log dừng, tiếp tục và chạy lại](trace.json) · [Test](test_resume.py)

Host gọi execute với cùng file SQLite và run_id ổn định. Mỗi bước lưu toàn bộ trạng thái cần cho bước kế tiếp. Khóa chính (run_id, step) áp dụng cho checkpoint và tác dụng phụ. BEGIN IMMEDIATE tuần tự hóa hai phiên cùng ghi. Nếu đã có checkpoint, host đọc lại và bỏ qua bước đó.

1. investigate lưu kết quả kiểm chứng từ AG06.
2. publish_report ghi báo cáo nội bộ rồi dừng theo kịch bản thử.
3. Mở lại kết nối, bỏ qua hai bước đầu và record_review ghi sự kiện kiểm toán. Chạy lại lần ba bỏ qua cả ba bước.

Mỗi lần ghi và checkpoint tương ứng dùng chung giao dịch. Test gây lỗi sau INSERT nhưng trước checkpoint để xác minh rollback. Cam kết chống trùng áp dụng trong SQLite này. Nếu tích hợp API ngoài, bên nhận cũng phải xử lý cùng khóa idempotency.

Chạy `python -B -m AG09.resume` và `python -B -m unittest discover -s AG09 -v` từ gốc repo. Demo dùng database tạm, giữ log JSON. Phiên thực cần giữ file database giữa các lần chạy.
