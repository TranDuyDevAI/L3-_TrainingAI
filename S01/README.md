# S01 · Agent Skill anatomy

[Thư mục xray-preflight](../.agents/skills/xray-preflight/) · [SKILL.md](../.agents/skills/xray-preflight/SKILL.md) · [Ảnh chụp log](skill-call.png) · [Log gốc](run.txt)

Skill giúp kỹ sư XRayAI kiểm tra cấu hình trước khi huấn luyện. Tên trong YAML trùng tên thư mục. Trường description giúp agent nhận ra yêu cầu kiểm tra trùng bệnh nhân, trọng số khởi tạo và số đầu ra. Phần thân hướng dẫn cách đọc audit và xử lý lỗi. [Script đi kèm](../.agents/skills/xray-preflight/scripts/check.py) dùng lại [validator G1](../G1/guard.py).

## Một lần gọi thực tế

[Agent Python](demo.py) gửi tên và mô tả skill cùng yêu cầu cho Qwen3 qua Ollama. Model chọn giữa xray-preflight và no_match. Python đối chiếu tên, kiểm tra đường dẫn script trong hướng dẫn rồi gọi script đã đăng ký. Đây là demo agent tự xây dựng với một skill. Ảnh chụp log của demo, không xác nhận Codex tự khám phá skill.

Lần đầu yêu cầu tên dạng chuỗi, model chọn no_match. Sau khi làm rõ điều kiện và dùng JSON có khóa skill, model chọn đúng. Audit giả lập có 2 bệnh nhân trùng giữa các tập nên validator trả BLOCK với lỗi SPLIT. Không khởi chạy training.

![Log gọi skill bằng Ollama](skill-call.png)

## Chạy lại từ thư mục gốc

Dùng Python 3.12 hoặc 3.13 và Ollama đang chạy với qwen3:4b.

```powershell
python -m pip install PyYAML jsonschema
python S01/demo.py
```
