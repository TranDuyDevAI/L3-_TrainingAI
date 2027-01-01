# R01 · Retrieval pipeline — XRayAI

**Mục tiêu / yêu cầu:** chia đoạn, tạo chỉ mục, truy xuất top-k, ráp ngữ cảnh và trả lời có citation từ tài liệu dự án; có ít nhất 3 ví dụ, kiểm được nguồn. Không dùng ảnh X-quang, DICOM hay hồ sơ bệnh nhân.

## Dữ liệu và pipeline
[Manifest](manifest.json) ghi snapshot revision, 11 ranges, SHA-256 và quyền read developer trong README, training README, threshold report và skill preflight. 34 chunks bảo toàn dòng, giới hạn 1.000 ký tự/chunk. Hash không khớp thì dừng để review lại snapshot. Phân biệt scratch pilot, fine-tune AUTO_320 và AGENTS_320; kết quả validation không phải final test.

```mermaid
flowchart LR
 A[Docs allowlist + hash] --> B[Line chunks metadata]
 B --> C[BM25 index]
 Q[Question] --> D[Scope + role filter]
 C --> E[Rank top 3]
 D --> E
 E --> F[Prompt user turn with chunks]
 F --> G[Qwen or extractive reference]
 G --> H{Exact quote + citation validation}
 H -->|pass| I[Quote with source]
 H -->|missing or invalid| J[Not found]
```

BM25 với chuẩn hóa tiếng Việt, lọc access trước ranking, lexical coverage, top-k tối đa 3, ưu tiên revision mới cùng topic. Optional dense adapter Ollama /api/embed với model+digest rõ ràng, RRF sau lexical gate; không gọi ngoài loopback. Baseline thực tế là BM25 + extractive, dense fixture chỉ kiểm giao thức. Claim chỉ được render khi quote là đoạn nguyên văn thuộc chunk đã retrieve, ID/line/date/hash hợp lệ, có từ khóa liên quan. Đây là gate cú pháp và lexical, không thay thế kiểm semantic của người.

[Pipeline](pipeline.py) · [Optional embedding](ollama_embed.py) · [Test](test_pipeline.py) · [Kết quả có citation thật](../R02/results.json) (9 câu trả lời được, chứa từng quote, source, revision và SHA). Ví dụ truy vấn:

```powershell
python -B -m R01.pipeline "AUTO_320 plateau dừng sau bao nhiêu vòng?"
python -B -m R01.pipeline "DenseNet121 full4070 scratch best.pth chọn theo macro Average Precision nào?"
python -B -m R01.pipeline "REFINE320 GroupKFold chọn ngưỡng validation như thế nào?"
python -B -m R01.pipeline "What is final test AUROC score?"
python -B -m R01.pipeline "AUTO_320 plateau dừng sau bao nhiêu vòng?" --ollama
```

Không có nguồn → chính xác “Không tìm thấy thông tin trong tài liệu XRayAI.”. Cấm quyết định lâm sàng, không điền metric test thiếu. Optional --embedding-model và --embedding-digest phải khớp tags local đã được xác nhận; không mặc định tải model khác. Role chỉ do host tin cậy cấp, không lấy từ request. Không coi corpus nhỏ là vector DB production.
