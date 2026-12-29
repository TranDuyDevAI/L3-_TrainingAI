# S02 · Nạp skill theo nhu cầu trong XRayAI

[Trace thật từ Ollama](trace.json) · [SKILL.md](../.agents/skills/xray-preflight/SKILL.md) · [Bộ nạp](loader.py) · [Demo](demo.py) · [Kiểm thử](test_loading.py)

Skill xray-preflight dài **29 dòng, 383 từ** khi đo sau lần chạy. Bộ kiểm thử dùng mốc dưới 500 dòng. Script kiểm tra cấu hình được giữ ở file riêng để agent không phải đọc mã nguồn khi chọn skill.

| Tầng | Khi nào nạp | Bằng chứng |
|---|---|---|
| 1. Metadata | Mọi yêu cầu | Đọc từng dòng ở chế độ nhị phân không đệm đến dấu kết thúc YAML. Chỉ gửi name, description và câu hỏi cho bộ chọn Qwen3 4B của S04. |
| 2. Hướng dẫn | Model chọn đúng xray-preflight | Host mở lại file tại start_byte bằng số byte đã đọc ở tầng 1, kiểm tra hướng dẫn và dừng nếu thiếu audit. |
| 3. Tài nguyên | Đã có audit | Host gọi [checker cố định](../.agents/skills/xray-preflight/scripts/check.py) qua stdin, ghi mã thoát và kết quả. |

## Kết quả 4 lượt chọn bằng qwen3:4b

| Yêu cầu | Tầng đã nạp | Kết quả |
|---|---|---|
| Giải thích pretrained và scratch | 1 | SKIP |
| Kiểm tra trước train, chưa có audit | 1 → 2 | WAIT |
| Audit có 2 bệnh nhân trùng giữa các tập | 1 → 2 → 3 | BLOCK, mã SPLIT |
| Audit scratch, không trùng, 14 đầu ra | 1 → 2 → 3 | READY |

Trace ghi thao tác của ứng dụng Python. Model chọn skill, host đọc hướng dẫn và thực thi script. Các audit là dữ liệu mẫu. READY chỉ hiển thị quyết định, không chạy training.

## Tái hiện từ thư mục gốc

Dùng Python có PyYAML và jsonschema. Lệnh đầu dùng lại lựa chọn đã lưu và chạy lại checker cục bộ. Lệnh sau cần Ollama với qwen3:4b và sẽ cập nhật trace.json khi cả bốn ca đạt.

~~~powershell
python -B -m unittest discover -s S02 -v
python -B -X utf8 S02/demo.py
~~~

Test kiểm tra ranh giới byte bằng phần thân có UTF-8 lỗi, chặn skill lạ, kiểm tra không nạp thừa khi SKIP hoặc WAIT và đối chiếu trace với kết quả checker. Số byte có thể khác khi Git đổi kiểu xuống dòng.
