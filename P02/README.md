[P02 · Bài nộp cập nhật với 5 ví dụ, 2 model và 2 tập kiểm tra](xray/)

[P02 vòng 2 · Prompt, bằng chứng và kết quả Gemma3 1B / Qwen3 4B](xray/README.md)

**Current project → [P02 · X-ray training log routing](xray/README.md)**

The original booking exercise is retained below for comparison.

# P02 · Few-shot classification of room requests

Adding 12 labeled examples improved **lexical classifier accuracy by 38.89 percentage points** on the same 18 messages. This is a deterministic nearest-neighbor experiment. The optional LLM comparison below has not been run.

| Intent | Definitions only | Definitions + examples |
|---|---:|---:|
| BOOK | 6/6 | 6/6 |
| CHANGE | 1/6 | 5/6 |
| CANCEL | 3/6 | 6/6 |
| **Overall** | **10/18 (55.56%)** | **17/18 (94.44%)** |

## Experimental design

The [synthetic holdout](holdout.csv) was [committed before evaluation](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/df6503d8c2baf71b684539b7f9d8eedc84185a6b). The script checks its SHA-256 after normalizing line endings and rejects duplicate token sets. Gold labels are used only for scoring.

Both runs use the same bilingual intent descriptions, lowercase word sets, binary cosine similarity and first-match tie breaking. Only the second run adds the following labeled reference phrases. Each intent includes four examples spanning informal Vietnamese, English and different ways of expressing an action.

| BOOK | CHANGE | CANCEL |
|---|---|---|
| Mượn chỗ học cho bốn bạn | Lùi giờ họp một tiếng | Trả lại phòng vì bận |
| Đăng ký phòng máy tính | Chuyển sang ngày khác | Bỏ suất đã đặt |
| Book a quiet room | Move my meeting to Monday | Please cancel my reservation |
| Giữ chỗ tối thứ tư | Sửa số khách tham dự | Xóa lịch vì không dùng nữa |

## Reproduce

From the repository root with Node.js 20+ run `node P02/evaluate.mjs`. No packages are required. Compare stdout with the recorded predictions below. Totals go to stderr.

```csv
id,gold,zero,few
01,BOOK,BOOK,BOOK
02,CANCEL,CANCEL,CANCEL
03,CHANGE,CHANGE,CHANGE
04,BOOK,BOOK,BOOK
05,CHANGE,BOOK,CHANGE
06,CANCEL,BOOK,CANCEL
07,CHANGE,BOOK,CHANGE
08,BOOK,BOOK,BOOK
09,CANCEL,BOOK,CANCEL
10,BOOK,BOOK,BOOK
11,CANCEL,CHANGE,CANCEL
12,CHANGE,BOOK,CHANGE
13,CANCEL,CANCEL,CANCEL
14,CHANGE,BOOK,CHANGE
15,BOOK,BOOK,BOOK
16,CHANGE,BOOK,CANCEL
17,BOOK,BOOK,BOOK
18,CANCEL,CANCEL,CANCEL
```

Seven errors were corrected and no correct answers regressed. For example, “Lùi giờ” in row 05 matched a rescheduling example. Row 16 remained wrong. The word “không” matched a cancellation example even though the user was asking to move the meeting. Ties with no shared words default to BOOK, favoring that class.

**Limitations.** The author saw the holdout while writing examples. Several phrases overlap, so these scores measure coverage on this small fixed set. Independent data is needed to estimate generalization.

## Optional LLM prompt comparison

With Ollama running locally and gemma3:1b already available, run in PowerShell from the repository root:

```powershell
$env:OLLAMA_MODEL = "gemma3:1b"
node P02/evaluate.mjs > ollama-results.csv
Remove-Item Env:OLLAMA_MODEL
```

See [prompt() in the evaluator](evaluate.mjs). Both prompts use the same instructions, definitions, request and single-label output contract. Only the XML examples element changes from an empty list to the 12 input-label pairs. Each call starts fresh with temperature 0 and seed 42. Invalid outputs count as errors. Report these results separately.
