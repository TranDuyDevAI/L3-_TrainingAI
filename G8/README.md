# G8 · Harness — self-assessment evidence

| DoD | Nội dung | Minh chứng |
|---|---|---|
| 1 | Harness là lớp runtime bao quanh model; điều phối context, action, tool, observation, permissions, budget, trace; skill đóng gói hướng dẫn/tài nguyên tái sử dụng | [H01](../H01/), [H02](../H02/) |
| 2 | Skill vòng đời discover metadata → select → activate/load body → run resource khi cần → exit; host execute còn model propose | [loader](../H02/loader.py), [trace](../H01/trace.json) |
| 3 | Khi cần nhiều tool, vòng lặp và quyền thì harness thay vì prompt đơn; khi tác vụ lặp có quy trình chuyên biệt thì skill thay vì prompt dài tất cả | preflight trước trial và review log |
| 4 | XRayAI audit READY/BLOCK, ask training, deny delete, timeout và replay/trace; preflight không tự cho phép train | [policy](../H01/policy.json), [test](../H01/test_runtime.py) |
| 5 | So sánh tự viết với framework có sẵn; tiêu chí dưới đây | [A04](../A04/), [W03](../W03/) |

## Chọn tự viết hay framework
| Tiêu chí | Harness Python tự viết | Framework orchestration (ví dụ LangGraph / agent SDK) |
|---|---|---|
| Persistence | SQLite service report và feedback, không resume mid-turn | thường có checkpointer/session tùy cấu hình |
| Approval | ask trả approval_required, không có resume tự động | thường có human interrupt/resume, vẫn cần policy |
| Tracing | JSON events, trace ID, model digest, metrics local | có tích hợp tracing; cần cấu hình privacy |
| Sandbox | fixed subprocess + path/allowlist; không isolation OS | framework không mặc nhiên sandbox; cần sandbox/container riêng |
| Chi phí | ít phụ thuộc, dễ audit policy nhỏ | nhiều abstraction, phù hợp state graph phức tạp; cần review stack/cost |

Chọn tự viết cho một tool có phạm vi nhỏ nhằm kiểm chứng policy rõ, giữ A01/A04. Nếu nhiều agent, checkpoint dài, approval real-time hoặc fan-out, cân nhắc framework sau review. Đây là so sánh kiến trúc, chưa benchmark hoặc triển khai framework. Chưa xác nhận mentor hiểu bài hay approval production; tài liệu và test do ChatGPT hỗ trợ.
