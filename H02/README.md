# H02 · Running skills inside a harness — XRayAI

**Mục tiêu / yêu cầu:** chứng minh discovery → chọn → load → chạy skill trong harness, progressive disclosure 3 mức kèm trace và lỗi. Tái sử dụng [.agents/skills/xray-preflight](../.agents/skills/xray-preflight/SKILL.md) và [S02 loader](../S02/loader.py).

| Mức | Thời điểm | Bằng chứng trace |
|---|---|---|
| 1 metadata | Khởi tạo registry: name, description của planner/preflight/reviewer; chưa gửi body | skill_discovered, level 1 |
| 2 body | Khi model chọn preflight và host allowlist chấp nhận | skill_selected, skill_loaded, level 2 + SHA256 |
| 3 resource | Khi model gọi preflight_check, host kiểm quyền, chỉ chạy scripts/check.py cố định | permission, resource_loaded, level 3 + SHA256, tool_result |

[Loader](loader.py) · [Trace đầy đủ](../H01/trace.json) · [Test](test_loader.py) · [Runtime](../H01/runtime.py).

Luồng input fixture: aggregate audit {"pretrained":false,"patient_overlap":0,"num_outputs":14} → READY; overlap=2 → BLOCK SPLIT. Skill hiện có dùng scratch rule cho pilot, không áp dụng nhầm sang fine-tune AUTO_320. Nếu chọn xray-planner ngoài quyền hoặc gọi khi chưa active, dừng; không tự nạp tài nguyên còn lại. Giới hạn body 6 KB, audit 4 KB, kiểm đường dẫn, subprocess timeout; trace không lưu nội dung audit hay prompt. Không tự kích hoạt train.

```powershell
python -B -m H01.demo
python -B -m unittest H02.test_loader H01.test_runtime -v
```

Bằng chứng validator thật + model reference; fixture Ollama kiểm wiring trong W03. Chạy Qwen local thật cần đúng model pin và môi trường Duy đã dùng; không có neural run mới trong CI này.
