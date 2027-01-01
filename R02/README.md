# R02 · Groundedness evaluation — XRayAI

**Mục tiêu / yêu cầu:** đo retrieval riêng generation, phát hiện câu trả lời bịa citation, thử câu thiếu nguồn, phân tích lỗi và cải tiến. Bộ câu hỏi do trợ lý soạn từ corpus kỹ thuật (không human panel, không benchmark y khoa).

| Metric | Baseline (dev, 14) | Sau sửa (dev, 14) | Holdout nhỏ (6) |
|---|---:|---:|---:|
| Recall@3 | xem baseline.json | 1.000 | 1.000 |
| Precision@3 (denominator 3) | xem baseline.json | 0.333 | 0.333 |
| MRR | xem baseline.json | 0.944 | 1.000 |
| Relevant answer | 8/9 | 9/9 | 4/4 |
| Correct abstention | 4/5 | 5/5 | 2/2 |
| Groundedness (exact quote / claims) | xem baseline.json | 1.000 | 1.000 |
| Citation accuracy | xem baseline.json | 1.000 | 1.000 |
| Unsupported claims | xem baseline.json | 0 | 0 |

Recall = retrieved gold / all gold; precision = retrieved gold / 3, MRR = 1 / rank gold đầu tiên; chỉ tính câu có gold. Groundedness = claim trích nguyên văn từ nguồn retrieved / claims sinh ra; citation accuracy = claim có đúng source + SHA / claims. Relevance kiểm gold citation + fragment đáp án; abstention đo câu không có gold, không tính câu trống là groundedness 100%. Gold chỉ một đoạn/câu nên precision@3 1/3 không nói rằng mọi đoạn khác vô ích.

Lỗi trước sửa: nhầm tài liệu AUTO_320 với AGENTS_320, câu thiếu final test score có thể trích validation; thêm identifier gate, coverage, scope, exact citation gate. [Baseline](baseline.json), [dev](cases.json), [kết quả](results.json), [holdout](holdout.json), [kết quả holdout](holdout-results.json), [eval](evaluate.py), [tests](test_evaluate.py). Holdout nhỏ được soạn thêm sau sửa, không độc lập và không blind; không suy rộng 100% ra production.

```powershell
python -B -m R02.evaluate
python -B -m R02.evaluate --cases R02/holdout.json --output R02/holdout-results.json
python -B -m unittest R01.test_pipeline R02.test_evaluate -v
# Chỉ khi model local đúng pin; xuất riêng, không ghi đè baseline
python -B -m R02.evaluate --ollama --output R02/live-results.json
```

Backend số liệu trên là extractive reference chạy thật, không phải Qwen inference. Test generator giả mạo citation phải abstain; HTTP fixture test JSON + model pin. Cần chạy live Ollama, human review, mở rộng unseen corpus và semantic evaluation trước production.
