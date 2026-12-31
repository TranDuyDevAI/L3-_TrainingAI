# AG07 · Kiểm chứng báo cáo AP

[Code](review.py) · [Ba vòng và phản hồi](rounds.json) · [Kiểm thử](test_review.py)

CLI bật inject_error để thử kết luận sai. Vòng 1 sửa improved thành false theo dữ liệu AG06. Vòng 2 thay nhãn AP bằng tên nêu đủ hai mốc. Vòng 3 kiểm tra schema, dữ liệu, nhãn và đọc lại file tạm trước khi gọi Qwen3:4b qua Ollama. Model chỉ nhận nhãn để chấm độ rõ. Thử nghiệm ban đầu cho thấy model có thể chấp nhận nhãn AP quá ngắn nên quy tắc này nằm trong code.

Tối đa 3 vòng tính cả bản đầu. Ca mô phỏng fixture_always_revise chuyển human_review khi hết vòng. Lỗi model cũng chuyển người duyệt. Hàm review mặc định không tiêm lỗi.

Chạy `python -B -m AG07.review` rồi `python -B -m unittest discover -s AG07 -v` từ gốc repo.
