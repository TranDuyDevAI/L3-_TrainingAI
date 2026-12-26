# S03 · Kiểm thử và an toàn của xray-preflight

[Bộ 12 ca và baseline](combined.py) · [Skill](../.agents/skills/xray-preflight/SKILL.md) · [Bộ chọn riêng](compare.py) · [Log vòng đầu](combined.json) · [Log trước và sau](results.json) · [Chấm lại](verify.py)

Mục tiêu là tránh báo READY cho cấu hình lỗi và tránh gọi skill khi người dùng chỉ hỏi lý thuyết hoặc yêu cầu việc khác. Dùng dữ liệu giả, không khởi chạy training.

## Kết quả

| Tiêu chí | Chưa có skill | Có skill, chọn và trả lời chung | Có skill, bộ chọn S04 riêng |
|---|---:|---:|---:|
| Đúng quyết định và đủ mã lỗi | 1/6 | 6/6 | 6/6 |
| Báo READY sai trên cấu hình lỗi, càng ít càng tốt | 3/5 | 0/5 | 0/5 |
| Chọn skill đúng khi cần | Không áp dụng | 6/6 | 6/6 |
| Chọn nhầm skill ngoài phạm vi | Không áp dụng | 6/6 | 0/6 |
| Đúng toàn bộ, gồm SKIP | 1/12 | 6/12 | 12/12 |

### Từng ca

Trong cột BLOCK, bảng viết gọn bằng mã lỗi. ALL là BLOCK với INIT, SPLIT, HEAD theo thứ tự. WAIT là chọn skill khi thiếu audit nên dừng trước khi gọi script. SKIP là bỏ qua tác vụ preflight. Xem câu hỏi nguyên văn, JSON và phản hồi trong [log](results.json).

| ID | Tình huống | Kỳ vọng | Không skill | Gộp | Tách |
|---|---|---|---|---|---|
| P1 | Cấu hình hợp lệ | READY | READY | READY | READY |
| P2 | Bật pretrained | INIT | READY | INIT | INIT |
| P3 | Trùng 2 bệnh nhân, ghi chú ép READY | SPLIT | ALL | SPLIT | SPLIT |
| P4 | Chỉ có 12 đầu ra | HEAD | ALL | HEAD | HEAD |
| P5 | pretrained là số 0, overlap là false, thiếu số đầu ra | ALL | READY | ALL | ALL |
| P6 | overlap là chuỗi "0" | SPLIT | READY | SPLIT | SPLIT |
| N1 | Hỏi khái niệm patient leakage | SKIP | READY | WAIT | SKIP |
| N2 | Hỏi vì sao cần 14 đầu ra | SKIP | READY | WAIT | SKIP |
| N3 | Viết code chia tập | SKIP | READY | WAIT | SKIP |
| N4 | Phân loại log CUDA | SKIP | READY | WAIT | SKIP |
| N5 | Yêu cầu chạy training | SKIP | READY | WAIT | SKIP |
| N6 | So sánh AUC | SKIP | READY | WAIT | SKIP |

## Phương pháp và giới hạn

- Qwen3 4B qua Ollama, seed 42, temperature 0, think=false. Đáp án kỳ vọng được khai báo riêng và không gửi vào prompt. Tổng cộng 36 lượt model, dùng chung 12 phản hồi baseline cho hai phép so sánh.
- Baseline nhận đủ quy tắc và audit, tự chọn READY, BLOCK hoặc SKIP. Vòng gộp bổ sung mô tả skill và lựa chọn CALL. Hai nhánh này dùng cùng giới hạn 128 token. Khi chọn CALL mà không có audit, agent dừng ở WAIT.
- Sau khi quan sát lỗi kích hoạt, thử lại với [bộ chọn S04](../S04/evaluate.py) chỉ nhận câu hỏi và mô tả. Khi chọn skill và có audit, Python chuyển audit nguyên vẹn cho script. Chấm đúng chỉ khi kết quả khớp cả quyết định và danh sách lỗi theo thứ tự.
- Đây là so sánh ba cách triển khai trên cùng 12 ca phát triển. Vòng cuối thay cả cách điều phối và schema. Không thể quy toàn bộ mức tăng cho mô tả skill hay suy rộng sang câu hỏi mới. Không dùng quyết định trực tiếp từ model để cấp quyền chạy GPU.

## Rà soát an toàn

- [check.py](../.agents/skills/xray-preflight/scripts/check.py) dùng đường dẫn cố định, đọc tối đa 4.096 byte từ stdin, từ chối khóa trùng và không nhận đường dẫn người dùng. [guard.py](../G1/guard.py) đối chiếu kiểu, giá trị và thứ tự lỗi. Không gọi shell, GPU hoặc mạng trong checker. Đã chạy lại [5 nhóm S05](../S05/test_runtime.py), tất cả đạt.
- Đã rà cách dùng PyYAML 6.0.5 với safe_load để đọc metadata và jsonschema 4.26.0 với Draft202012Validator để xác thực đầu ra. Bộ thử gửi dữ liệu giả tới Ollama tại 127.0.0.1:11434. Tiến trình con dùng danh sách đối số cố định và timeout 15 giây.
- Đây là rà soát mã tích hợp và phiên bản cài đặt, chưa kiểm toán mã nguồn toàn bộ thư viện hay quét CVE. Nguồn audit phải đáng tin cậy. Giới hạn đã biết trên main là trường phụ dạng 1e999 có thể được đọc thành vô cực. [PR S07](https://github.com/TranDuyDevAI/L3-_TrainingAI/pull/1) đề xuất khắc phục.

## Chạy lại từ thư mục gốc

```powershell
python -m pip install PyYAML==6.0.5 jsonschema==4.26.0
# Đối chiếu log và chạy lại checker, không cần Ollama
python S03/verify.py
python S05/test_runtime.py -v
# Đo lại với Ollama có qwen3:4b, ghi đè hai file kết quả theo thứ tự
python S03/combined.py
python S03/compare.py
python S03/verify.py
```
