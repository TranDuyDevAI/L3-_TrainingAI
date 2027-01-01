# W02 · Đo chất lượng và chi phí khi thêm model

[Workflow](evaluate.py) · [Log 30 lượt gọi](results.json) · [8 log từ P02](../P02/xray/fresh.csv)

Chạy `python -B -m W02.evaluate` tại gốc repo với Ollama. Đánh giá cùng 8 log đã dùng ở P02 và hai ca cần chuyển người xem. Mỗi đầu vào chỉ có một lượt đánh giá mỗi chế độ. Hai nhánh gửi đồng thời cùng tác vụ cho Qwen và Gemma, sau đó yêu cầu đồng thuận và vượt gate W01. Ollama có thể xếp hàng các yêu cầu. Không có vòng lặp sửa câu trả lời.

| Chế độ | Đúng tuyến | Đúng tuyến và mọi phiếu hợp lệ | Token vào + ra | Tổng thời gian |
|---|---:|---:|---:|---:|
| Qwen | 10/10 | 10/10 | 3.842 | 4.333 ms |
| Qwen + Gemma | 10/10 | 9/10 | 7.853 | 6.914 ms |

U1 vẫn trả ESCALATE an toàn nhưng Gemma gặp invalid_stage nên mất điểm theo tiêu chí nghiêm ngặt. Chọn Qwen đơn cho W03. Token đo lượng xử lý, chưa quy đổi điện năng hoặc tiền. Mẫu nhỏ và đã biết, chưa đánh giá độc lập trên lưu lượng thực.


## Bổ sung DoD G7
Mỗi nhánh chạy trong subprocess với deadline 25 giây riêng, timeout hoặc lỗi trả phiếu không hợp lệ và gate chuyển ESCALATE. Thử ngoại tuyến trong [test DoD](../G7/test_dod.py). Bảng đo bên trên là lần chạy thật trước thay đổi này; cần chạy lại trên Ollama để đo thời gian mới.
