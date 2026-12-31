# M3 · Quy tắc đo chọn tool

Chốt 24 câu Việt/Anh trước khi chạy. Mỗi nhóm 6 câu, gồm 3 tool đọc và none (không gọi). Mỗi câu độc lập, một lần dự đoán bằng Qwen3:4b, temperature 0, seed 42. Chỉ gửi mô tả chung và câu hỏi. Không đưa ID hay nhãn vào prompt.

- Selection accuracy = số tên khớp nhãn / 24, bao gồm none. JSON hỏng tính sai.
- Argument validity = số đề xuất gọi tool đúng schema của tool đã chọn / số đề xuất gọi tool. Tên lạ tính sai. Không tính none. Báo thêm số ca khớp cả tên và tham số trên 18 câu cần tool để phát hiện bỏ sót hoặc chọn đúng tên nhưng sai giá trị.
- Exact match = khớp tên, schema và giá trị tham số / 24. none yêu cầu object rỗng.
- Ngưỡng nội bộ đề xuất trước khi đo: selection >= 90%, validity >= 95%, exact >= 85%, đủ 6/6 ca cần tránh gọi. Đề bài chỉ yêu cầu đo, không nêu ngưỡng cụ thể.
- Chấm đề xuất, không thực thi yêu cầu của model. Quyền truy cập do host T03 xử lý riêng. Ghi lại lần đầu nếu tinh chỉnh. Không dùng số liệu này làm bằng chứng tổng quát hóa ngoài bộ câu hỏi.
