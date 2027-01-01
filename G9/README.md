# G9 · RAG — self-assessment evidence

| DoD | Giải thích và bằng chứng |
|---|---|
| 1 | RAG truy xuất nguồn ngoài model tại thời điểm hỏi để giảm hallucination; eval retrieval tách khỏi generation. [R01](../R01/), [R02](../R02/) |
| 2 | Retrieve → augment → generate → verify citation hoặc abstain; recall@k/precision/MRR riêng relevance/groundedness/citation/abstention. [evaluation](../R02/evaluate.py) |
| 3 | Classic one-shot khi câu hỏi cụ thể; agentic khi câu hỏi thành nhiều subquestion và cần tìm bổ sung. Không dùng agentic vô hạn. [agentic_search](../R01/pipeline.py) |
| 4 | Case XRayAI tìm plateau, architecture scratch, ngưỡng validation; không trộn AUTO_320 với AGENTS_320, không bịa final test AUROC, không chẩn đoán. [cases](../R02/cases.json), [results](../R02/results.json) |
| 5 | Prompt system hướng dẫn quote-then-answer, chính xác câu not-found, chunk ID/title/date/source ở user turn, prefer latest same-topic, exact quote + citation gate; injection là dữ liệu không phải lệnh. [code](../R01/pipeline.py), [test](../R01/test_pipeline.py) |
| 6 | Long context vs retrieve/agentic và stop rule ở dưới; budget và hai-source condition runnable. [tests](../R01/test_pipeline.py) |

## Khi nào long context, khi nào retrieval?
Corpus được phép hiện 34 chunks, long context có thể phù hợp lần đọc toàn bộ docs khi nhỏ, latency/token thấp và cần tổng hợp toàn cảnh. Nhưng gửi mọi đoạn làm tăng token, giảm kiểm soát quyền, mở rộng bề mặt injection và khó citation. Chọn retrieval top 3, max 3 KB nội dung/chunk tổng cộng (chưa tính metadata/prompt), scope/role trước retrieval, kiểm hash. Với câu đơn dùng classic; nếu nhiều subquestion gọi agentic bounded với tối đa 3 subquestions, 1–3 truy vấn định trước mỗi subquestion, tổng tối đa 6 tìm kiếm (mặc định 4). Dừng mỗi subquestion khi đủ 2 source files độc lập hoặc budget của subquestion/tổng hết; thiếu nguồn thì abstain. Không tăng quyền, không thu thập thêm từ web. Agentic function minh họa stop policy, không phải một agent LLM tự lập kế hoạch đã benchmark.

Số liệu [dev/holdout](../R02/README.md) là reference offline trên corpus nhỏ, không phải chứng nhận accuracy model hoặc human eval. [E2E](../W03/e2e.json), [full regression](test-results.txt). DoD self-assessment có code/tài liệu do ChatGPT hỗ trợ; cần Duy đọc và mentor chấm.
