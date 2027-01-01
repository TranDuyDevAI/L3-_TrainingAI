# Hiệu chuẩn evaluator với người đánh giá

Trạng thái: chưa có đánh giá người thật; không coi dữ liệu mô phỏng là human ratings.

Rubric cố định: Accuracy 60, Coverage 25, Evidence 15 như O03/grader.py.
Generator qwen3:4b, evaluator là chương trình Python đối chiếu nguồn. Vòng sửa chỉ giữ claim đã xác minh, điểm không giảm; dừng khi không tăng hoặc đủ 3 vòng.

Quy trình:
1. Chọn 30–50 bản nháp riêng biệt dựa trên snapshot kỹ thuật phi nhạy cảm (trộn bản đủ, sai, thiếu, có bằng chứng giả). Không dùng tập đã chỉnh prompt.
2. Gửi bản nháp và nguồn cho người đánh giá, ẩn điểm máy và phiên bản. Mỗi người ghi điểm 3 tiêu chí, lý do và ID.
3. So sánh điểm máy với human bằng MAE, tỷ lệ đồng thuận tại ngưỡng 95 và false accept. Xem xét các ca không đồng thuận, chỉnh rubric trên tập calibration rồi khóa ngưỡng.
4. Đánh giá lại trên holdout riêng trước khi khẳng định đã hiệu chuẩn. Giữ draft có điểm cao nhất đã xác minh, kể cả nếu vòng cuối kém hơn.
5. Lưu bảng human ratings đã khử định danh và báo cáo kết quả, có sự đồng ý của người đánh giá.

Chưa thu 30–50 điểm người thật, chưa thể ghi Đạt G6.6.
