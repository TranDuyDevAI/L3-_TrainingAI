# H01 · Agent harness basics — XRayAI

**Mục tiêu / yêu cầu:** giải thích harness bao quanh model, cấu hình runtime và quyền tool, có log thử thành công/thất bại. Dùng lại runtime A01/A04 và skill XRayAI, không tạo một agent chẩn đoán hay tự chạy training.

```mermaid
flowchart TD
  A[Audit tổng hợp trước training] --> B[Host runtime]
  B --> C[Model đề xuất JSON action]
  C --> D{Host validate schema, budget, policy}
  D -->|allow| E[Fixed preflight tool]
  E --> F[Observation READY hoặc BLOCK]
  F --> B
  D -->|ask/deny/timeout| G[Dừng + trace]
  B -->|verified finish| H[Kết quả + trace]
```

Model chỉ đề xuất; host quản lý context, phiên làm việc, discovery, quyền, thời gian, budget, dispatch, observation, stop và trace. Tool không được chọn lệnh shell, file path hay arguments tùy ý. READY chỉ nghĩa là aggregate audit vượt validator, **không** cho phép chạy training; không xác minh trực tiếp dataset thực.

| Config | Giá trị |
|---|---|
| Skill kích hoạt | xray-preflight |
| allow | preflight_check, script cố định |
| ask | start_training → approval_required, không thực thi |
| deny | delete_checkpoint, shell và mọi tool ngoài allowlist |
| Limits | 5 turns, 30 s, 10 s/call, 8.000 tokens, 9.000 credits (input + 2×output), 12 KB context, 512 output tokens |
| Stop | READY/BLOCK phải khớp observation; repeat, hết budget, deadline, model error, denied tool dừng fail closed |

[Runtime](runtime.py) · [Config](policy.json) · [Pinned model adapter](model.py) · [Trace](trace.json) · [Tests](test_runtime.py) · [H02](../H02/) · [A04 runtime kế thừa](../A04/).

```powershell
python -B -m H01.demo
python -B -m unittest H01.test_runtime H02.test_loader -v
```

Trace chạy thật validator Python với audit fixture READY, overlap BLOCK, ask, deny, sai skill. ReferenceModel chỉ là policy xác định, không gọi LLM; E2E kiểm tra thêm đúng giao thức Ollama bằng HTTP fixture. Máy có Ollama dùng W03 service --backend ollama với đúng digest Qwen3 4B ở P02; không kết luận chất lượng LLM từ fixture. Giới hạn process ngắt client, không bảo đảm provider cancel. Đây là permission gate, không phải OS sandbox; nên vận hành bằng tài khoản ít quyền, không cấp quyền vào dữ liệu bệnh nhân.
