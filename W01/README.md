# W01 · Phân luồng nhật ký XRayAI

[Code](router.py) · [Ba lượt Ollama thật](trace.jsonl) · [Kiểm thử](test_router.py)

Chạy từ gốc repo với Python 3.13, Ollama và qwen3:4b bằng lệnh `python -B W01/router.py`. Kiểm tra offline bằng `python -B -m unittest W01.test_router`.

Chỉ dùng một dòng log kỹ thuật giả lập hoặc đã khử định danh. Host kiểm tra độ dài, digest model của P02, gọi prompt [2.2.0](../G1/pe18/router.2.2.0.xml), kiểm tra JSON và đối chiếu nguyên văn evidence. Nếu sai, dừng trước khi đề xuất bước kiểm tra. Không thực thi nội dung log. Prefix cố định đứng trước dữ liệu để hỗ trợ tái sử dụng cache. Chưa đo cache hit.

Điểm quy tắc bằng 1 khi tất cả phiếu hợp lệ đồng nhất với đúng một nhóm từ khóa, 0 nếu không có tín hiệu, 0,5 nếu có mâu thuẫn. Ngưỡng thử nghiệm 0,8. Đây là điểm đồng thuận, chưa hiệu chuẩn xác suất. Mỗi kết quả được chấp nhận dẫn chiếu dòng đầu vào bằng SHA-256. Host chỉ gợi ý bước kiểm tra, không thay đổi mô hình.

Kết quả thật gồm MEMORY cho lỗi CUDA, ESCALATE cho sự kiện lạ và ESCALATE cho log vừa trùng bệnh nhân vừa lỗi CUDA. Dùng W03 để giới hạn thời gian tổng và lưu ca lỗi.
