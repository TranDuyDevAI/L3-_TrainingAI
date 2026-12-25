# S06 · Kiểm tra và sửa cấu hình XRayAI

[Quy trình trong SKILL.md](../.agents/skills/xray-preflight/SKILL.md#review-workflow) · [Log thực chạy](run.txt) · [Mã tái lập](demo.py) · [Validator S05](../.agents/skills/xray-preflight/scripts/check.py)

Skill chỉ đọc. Kỹ sư sửa cấu hình nguồn rồi gửi lại audit. Agent kiểm tra lại tất cả các trường, tối đa hai lần sửa sau lần kiểm tra đầu. Nếu không có bản mới hoặc bản gửi lại không đổi, giữ BLOCK. Khi script lỗi, dừng và báo lỗi. READY không cho phép tự khởi chạy training.

## Hai lần chạy có phản hồi

| Cấu hình nguồn giả lập | Kết quả | Điểm dừng |
|---|---|---|
| 12 → 14 đầu ra | BLOCK với HEAD → READY | Đã khớp 14 nhãn sau một lần sửa |
| 12 → 13 → 15 đầu ra | Cả ba lượt đều BLOCK với HEAD | Hết hai lượt sửa, chuyển cho kỹ sư. Bản 14 đầu ra thứ tư không được xét |

Demo Python gọi trực tiếp check.py, mô phỏng kỹ sư bằng dãy cấu hình có sẵn và tạo lại audit sau từng thay đổi. Đây là kiểm thử quy trình với dữ liệu giả lập, không đo khả năng tự sửa của LLM. Năm ca bổ sung kiểm tra thiếu audit ban đầu, đạt ngay, không gửi bản sửa, gửi lại bản cũ và đạt ở lần sửa cuối.

## Chạy lại

Từ thư mục gốc với Python đã cài jsonschema, chạy `python -B S06/demo.py`. Dòng cuối phải là `PASS: 7 scenarios`.
