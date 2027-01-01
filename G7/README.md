# G7 · Workflow — XRayAI

Phạm vi: trợ lý phân luồng log kỹ thuật đã khử định danh, đề xuất kiểm tra, không sửa dữ liệu hoặc chẩn đoán.

| DoD | Bằng chứng | Tự đánh giá |
|---|---|---|
| 1 W01 | [Router, schema/evidence gate, escalate](../W01/router.py), [trace Ollama](../W01/trace.jsonl), [tests](../W01/test_router.py) | Đạt |
| 2 W02 | [Parallel workflow, timeout độc lập và đối chiếu](../W02/evaluate.py), [rubric và đo chất lượng/chi phí](../W02/README.md), [kết quả](../W02/results.json), [test bổ sung](test_dod.py) | Đạt |
| 3 W03 | [CLI đã chạy local](../W03/demo.json), [runbook, owner đề xuất, kill switch, rollback](../W03/README.md), [test](../W03/test_app.py) | Một phần: chạy local, chưa xác nhận production owner/release |
| 4 W04 | [Checklist](../W04/README.md), [report p95/usage](../W04/operations.py), [test](test_dod.py) | Một phần: chưa xác nhận stack được duyệt |

Luồng: input → schema/evidence gate → route hoặc escalate → suggestion; hai model có thể chạy song song và chỉ đồng thuận mới được chấp nhận. Timeout nhánh dùng process riêng 25 giây; không cam kết Ollama server dừng ngay. Log một nhánh timeout được đánh dấu usage_unknown, không coi token 0 là chi phí thật.

Kết quả thực nghiệm cũ: 10/10 Qwen, 9/10 strict dual, 3842 vs 7853 token; vì chất lượng không tăng, chọn single. Test mới xác nhận điều khiển nhánh, chưa đo lại latency/token bằng model trên phiên bản mới. Bản chạy local v1 có trace ID, model digest, SQLite, STOP, replay. Rollback về phiên bản duyệt hoặc phân loại thủ công. Owner repo TranDuyDevAI là đề xuất vận hành, cần owner xác nhận. Feedback: tạo issue tại repo kèm trace ID, route kỳ vọng, không đưa log thô/bệnh nhân.

Chạy: `python -B -m unittest W01.test_router W02.test_evaluate W03.test_app G7.test_dod -v`. Báo cáo local: `python -B -m W04.operations`. Chưa có production approval, giá điện hoặc số liệu dài hạn.

## local-v2 bổ sung
W03 đã có HTTP service + E2E trên loopback, feedback thực thi, pin, STOP/restart, RAG/harness, monitoring SQLite. [Runbook](../W03/README.md) · [E2E](../W03/e2e.json) · [Tests](../G9/test-results.txt). W03/W04 vẫn **một phần** ở gate production vì chưa xác nhận owner/stack/security/actual live model và vận hành thật dài hạn. 

## Bổ sung W03/W04
Đã có [diễn tập restart/secret rotation/STOP/fallback](../W04/rehearsal.json), [audit SQLite read-only](../W04/audit.py), [tests](../W04/test_rehearsal.py). Chi phí token thực cũ được tách riêng khỏi reference mới; nếu có tariff + wattage thì báo estimate, không khai tiền điện thật. Mentor xác nhận approved stack/owner/production độc lập với tự đánh giá.
