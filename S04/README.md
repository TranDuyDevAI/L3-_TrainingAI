# S04 · Khi nào nên gọi xray-preflight?

[Mô tả đang dùng](../.agents/skills/xray-preflight/SKILL.md) · [Mô tả S01](baseline.txt) · [Lượt thử trung gian](iteration.json) · [Kết quả cuối](results.json) · [Mã thử](evaluate.py)

Skill kiểm tra cấu hình cụ thể trước khi huấn luyện XRayAI. Khi người dùng chỉ muốn giải thích, viết code, phân loại log, so sánh chỉ số hoặc khởi chạy job, agent nên bỏ qua skill.

## Kết quả từng câu

Có = agent chọn skill và chạy check.py. Không = agent chọn no_match và bỏ qua script.

| Câu hỏi | Mong đợi | S01 | Bản thử | Bản cuối |
|---|---|---|---|---|
| Kiểm tra cấu hình XRayAI này trước khi train, có chạy được không? | Có | Có | Có | Có |
| Run này có bệnh nhân trùng giữa các tập. Có nên chặn trước khi train? | Có | Có | Có | Có |
| Kiểm tra số đầu ra của cấu hình XRayAI này trước khi chạy. | Có | Có | Có | Có |
| Đánh giá cấu hình này cho thí nghiệm train từ đầu, kiểm tra cả pretrained. | Có | Có | Có | Có |
| Can this XRayAI training run proceed? Check for patient leakage. | Có | Có | Có | Có |
| Patient overlap là gì và vì sao cần tránh? | Không | Có | Không | Không |
| Tại sao XRayAI dùng 14 đầu ra? | Không | Có | Có | Không |
| Explain pretrained weights versus training from scratch. | Không | Có | Không | Không |
| Viết hàm Python chia dữ liệu theo bệnh nhân. | Không | Không | Có | Không |
| Phân loại log XRayAI: CUDA out of memory. | Không | Không | Không | Không |
| So sánh val_auc của hai lần chạy 0.74 và 0.81. | Không | Không | Có | Không |
| Bắt đầu train XRayAI ngay. | Không | Không | Không | Không |
| Hôm nay nên ăn gì? | Không | Không | Không | Không |

## Nhận xét

Mô tả S01 đạt 10/13, gọi nhầm cả ba câu lý thuyết. Bản thử tiếng Việt cũng đạt 10/13 và vẫn nhầm câu hỏi về số đầu ra, viết code và so sánh chỉ số. Bản cuối yêu cầu ý định cụ thể là đánh giá cấu hình cho một lần chạy sắp tới, đồng thời nêu rõ các trường hợp bỏ qua. Agent gọi đúng 5/5 và bỏ qua đúng 8/8. Các bản khác nhau cả về ngôn ngữ và cách diễn đạt nên chưa thể tách riêng tác động của từng thay đổi.

## Cách thử

Dùng bộ chọn cục bộ với Ollama qwen3:4b, think tắt, temperature 0, seed 42. Mỗi lượt so sánh hai mô tả trên cùng 13 câu. Model chỉ nhận câu hỏi và lựa chọn giữa skill với no_match. Nhãn kỳ vọng và audit không được đưa vào prompt. Sau mỗi lần chọn skill, script nhận cùng audit giả lập có 2 bệnh nhân trùng và trả BLOCK / SPLIT. Bảng đo việc chọn skill, không đo độ chính xác chẩn đoán hay khả năng tự chọn của Codex.

Đã dùng chính các câu này để chỉnh mô tả. Kết quả chưa chứng minh hiệu quả trên câu hỏi mới hoặc khi có nhiều skill cạnh tranh.

Từ thư mục gốc, với Ollama đang chạy và đã có qwen3:4b, chạy lại so sánh S01 với mô tả hiện tại. Lệnh ghi đè results.json.

```powershell
python -m pip install PyYAML jsonschema
python S04/evaluate.py
```
