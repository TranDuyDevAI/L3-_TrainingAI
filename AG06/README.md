# AG06 · Lập lại kế hoạch điều tra AUTO_320

[Plan và Step có kiểu](planner.py) · [Kế hoạch, từng lần kiểm tra và kết quả](plans.json) · [Test](test_planner.py)

Host đọc tóm tắt, đọc các AP rồi so sánh với mốc hiện tại. Mỗi bước có done_when trỏ tới hàm kiểm tra trạng thái và AP, danh sách AP hợp lệ hoặc kết luận khớp dữ liệu. Chỉ bước đạt mới được lưu vào facts.

Trong injected_missing_trials, thử nghiệm cố ý trả danh sách rỗng ở nguồn A01. Host giữ bước đã đạt, đổi nguồn phần còn lại sang bản sao trong checkpoint A02 và đối chiếu tóm tắt trước khi tiếp tục. Không lượt nào vượt mốc. Nếu hai nguồn mâu thuẫn hoặc lần lập lại duy nhất vẫn thất bại, chuyển review.

Từ gốc repo chạy `python -B -m AG06.planner` và `python -B -m unittest discover -s AG06 -v`.
