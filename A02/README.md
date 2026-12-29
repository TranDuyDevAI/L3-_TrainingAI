# A02 · Tiếp tục điều tra AUTO_320 sau khi dừng

[Kế hoạch](plan.json) · [Trạng thái lúc dừng](first_checkpoint.json) · [Log trước](start.json) · [Log chạy tiếp](resume.json) · [Trạng thái cuối](checkpoint.json) · [Code](resume.py) · [Test](test_resume.py)

Agent dùng lại [vòng lặp A01](../A01/loop.py). Mục tiêu là kiểm chứng vì sao AUTO_320 dừng và có vòng nào vượt Macro AP tốt nhất hay không. Checkpoint ở đây lưu tiến trình điều tra của agent. Không nạp trọng số hoặc khởi động lại GPU training.

| Tiến trình Qwen3 4B qua Ollama | Hành động | Ngân sách cộng dồn |
|---|---|---|
| Python PID 3824 | Đọc summary, lưu trạng thái và thoát chủ động | 1 lượt, 108 token |
| Python PID 20804 | Khôi phục summary từ đĩa, đọc trials, gọi finish | 3 lượt, 506 token |

Kết quả verified. Ba vòng đều dưới AP 27,78% của epoch 5. Xem resumed_from và events trong resume.json để kiểm tra lượt đầu được giữ lại và không chạy lại summary.

## Tái hiện

Từ gốc repo với Ollama và qwen3:4b, chạy từng lệnh riêng. Có thể đóng terminal sau lệnh đầu. Hai lệnh đầu cập nhật các file minh chứng.

~~~powershell
python -B A02/resume.py start
python -B A02/resume.py resume
python -B -m unittest discover -s A02 -v
~~~

Host thay thế file checkpoint qua file tạm sau mỗi lượt đọc tool thành công. Khi resume, host kiểm tra kế hoạch, dữ liệu nguồn, quan sát và bộ đếm. Thời gian chờ giữa hai phiên không tính vào 180 giây hoạt động. Khi hoàn tất, resume lần nữa sẽ bị từ chối. Dùng start để bắt đầu lại. Tệp cục bộ được giả định đáng tin cậy, các kiểm tra nhằm phát hiện trạng thái không nhất quán.

Bộ kiểm thử ngoại tuyến đối chiếu hai PID, thứ tự hành động, số token và các trường hợp đổi nguồn, hỏng trạng thái hoặc đã hoàn tất.
