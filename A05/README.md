# A05 · Dọn ngữ cảnh khi kiểm tra AUTO_320

**[Bản ghi token trước và sau](tokens.json)** · [Quyết định lưu trên đĩa](memory.json) · [Mã đo](evaluate.py) · [Kiểm thử](test_context.py)

## Kết quả đo trên Qwen3:4b

|Bước|Token đầu vào trước|Sau|Đáp án cả hai lần|
|---|---:|---:|---|
|Đọc trạng thái dừng|516|44|plateau|
|Có thử nghiệm nào vượt AP tốt nhất?|524|133|no|
|Tổng|1.040|177|Giảm 863 token (82,98%)|

Ollama trả số token đầu vào qua `prompt_eval_count`. Mức giảm bằng (1.040 − 177) / 1.040. Bản ghi kèm prompt thực tế, câu trả lời và token đầu ra (`eval_count`, tổng 21 trước, 24 sau). Phép đo gồm bốn lần gọi riêng, mỗi bước chạy một lần cho mỗi cách, seed 42, temperature 0, cùng câu hỏi và schema trong từng cặp.

## Dữ liệu được giữ lại

- Mốc so sánh được dựng bằng cách gửi toàn bộ sự kiện cũ từ [A02](../A02/first_checkpoint.json) và [A04](../A04/plan.json) cùng [snapshot A01](../A01/snapshot.json) cho cả hai bước. Đây là thử nghiệm mô phỏng cách tích lũy lịch sử, không phải số đo chi phí vận hành trước đây.
- Bản gọn bỏ hẳn việc đọc hai log cũ. Host đọc snapshot tổng hợp và chỉ đưa trường status vào prompt đầu, sau đó chỉ đưa best_ap và trials vào prompt so sánh. Mỗi bước độc lập, không chuyển tiếp hội thoại.
- Host kiểm tra cả hai câu trả lời bằng dữ liệu gốc trước khi ghi kết quả. Nếu có sai lệch, chương trình báo lỗi và giữ nguyên file của lần thành công trước.
- File memory.json ghi nguồn, epoch, AP, trạng thái và quyết định giữ mốc epoch 5 vì 0,276385 < 0,277773. Có thể đọc lại sau khi đóng phiên. Đây là đề xuất cho AUTO_320, không thay đổi trọng số hoặc khởi động training.

## Tái hiện từ thư mục gốc

Chạy lệnh đầu với Ollama và qwen3:4b để cập nhật hai file JSON. Lệnh thứ hai kiểm tra ngoại tuyến trên log đã lưu.

~~~powershell
python -B A05/evaluate.py
python -B -m unittest discover -s A05 -v
~~~

Số token có thể thay đổi theo phiên bản model và mẫu prompt. Tỷ lệ trên chỉ áp dụng cho hai nhiệm vụ và lịch sử đã chọn.
