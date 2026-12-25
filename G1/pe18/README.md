# G1 · Mục 10 · PE18

Mỗi lần tạo prompt XRayAI đều dùng [bộ tạo XML](xray_templates.py) và một phiên bản cụ thể. Khi thay đổi nội dung, tạo file phiên bản mới, đăng ký trong RELEASES và cập nhật nơi gọi. Giữ lại file cũ để tái lập hoặc quay lui.

| Template ID | Phiên bản | Nơi sử dụng | Số lượt đã ghi |
|---|---|---|---:|
| preflight | [1.0.0](preflight.1.0.0.xml) | [Kiểm tra cấu hình](../guard.py) | 20 |
| metrics | [1.0.0](metrics.1.0.0.xml) | [Đọc chỉ số](../metrics/report.py) | 1 |
| router | [1.0.0](router.1.0.0.xml) | [P02 không có ví dụ](../../P02/xray/evaluate.py) | 16 |
| router | [1.1.0](router.1.1.0.xml) | [P02 có 4 ví dụ](../../P02/xray/evaluate.py) | 16 |

## Cách kiểm chứng

- Thiếu biến gây KeyError, biến thừa gây ValueError, giá trị không phải chuỗi gây TypeError. ID và phiên bản ngoài danh sách bị từ chối trước khi đọc file.
- Chỉ đặt biến trong nội dung văn bản XML. Escape ký tự đặc biệt trước khi thay thế một lần. Cặp ký tự $$ trong mẫu giữ nguyên dấu $ của khóa $schema. Parser đọc lại XML trước khi trả kết quả.
- [Nhật ký 53 lượt tạo prompt](events.jsonl) chứa thời gian UTC, ID từng lượt, ID mẫu, phiên bản, SHA-256 trên byte của file mẫu và trạng thái. Không ghi dữ liệu người dùng. Hash nhận diện bản mẫu, không phụ thuộc đầu vào.
- File log mặc định là ~/.xrayai/prompts.jsonl. Có thể đổi bằng biến môi trường XRAY_PROMPT_LOG. Mỗi lần render mẫu đã nạp đều ghi một dòng kể cả lỗi điền biến. Lỗi ghi log chặn trả prompt. Trạng thái rendered chỉ xác nhận tạo prompt, chưa xác nhận phản hồi mô hình.

## Chạy lại từ thư mục gốc

```bash
python -m pip install jsonschema==4.26.0
python G1/pe18/test_templates.py -v
python G1/test_guard.py
python G1/metrics/test_metrics.py
python P02/xray/evaluate.py
```

[4 kiểm thử PE18](test_templates.py) dùng log tạm riêng. Cả 4 đều đạt, cùng với 3 kiểm thử preflight và 4 kiểm thử metrics. Ba lệnh cuối tạo 53 bản ghi. P02 giữ nguyên 11/16 và 14/16 theo cách so khớp từ. Không cần gọi LLM để kiểm tra PE18.
