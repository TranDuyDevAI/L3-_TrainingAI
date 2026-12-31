# AG02 · Dừng điều tra và bàn giao

[CLI](exits.py) gọi [vòng lặp A01](../A01/loop.py). Chỉ verified được trả done. Mặc định 6 lượt, 12.000 token và 180 giây. Host chặn ba lần đọc giống nhau hoặc chuỗi A-B-A. Khi không thể hoàn thành, CLI in phiếu awaiting_human gồm người phụ trách, lý do dừng, dữ liệu đã đọc, phần thiếu và bước tiếp theo rồi thoát mã 2. Người vận hành đọc trực tiếp trên terminal và quyết định có mở phiên mới. Không tự thử lại hay gửi thông báo ra ngoài.

[Bảy ca mô phỏng](fixtures.json) kiểm tra hoàn tất, hết lượt, thiếu token, hết thời gian, lặp, dao động và từ chối. [Test](test_exits.py) kiểm tra thêm timeout giữa lượt và lý do lạ.

Chạy từ gốc repo bằng `python -B -m AG02.exits` để tạo fixture, `python -B -m unittest discover -s AG02 -v` để kiểm tra hoặc `python -B -m AG02.exits --live` để điều tra bằng Ollama.
