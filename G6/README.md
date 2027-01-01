# G6 · Orchestrator — XRayAI

Đề: O01–O03 đã được mentor duyệt trên roadmap; DoD còn cần 6 bằng chứng. Chỉ đọc dữ liệu kỹ thuật giả lập/đã khử định danh; không thực thi training.

| DoD | Bằng chứng | Tự đánh giá |
|---|---|---|
| 1 | [O01 controller](../O01/controller.py), [lý do định tuyến](../O01/README.md), [trace hai worker](../O01/routes.json), [test câu hỏi tự nhiên](test_dod.py) | Đạt |
| 2 | [Budget](../O02/budget.py), [log Ollama](../O02/demo.json), [thử lỗi](../O02/failures.json) | Đạt |
| 3 | [Rubric độc lập](../O03/grader.py), [vòng sửa](../O03/revision.json), [controller](../O01/controller.py) | Đạt |
| 4 | [Ca 403 và timeout](../O02/failures.json), [test giữ kết quả đã xác minh](test_dod.py) | Đạt |
| 5 | Fanout tối đa 2, chạy tuần tự concurrency=1, deadline/lời gọi 20s, tối đa 3 bước/worker; [test](test_dod.py), [hợp đồng worker nhỏ gọn](../A07/delegate.py), failed_subtasks trong run_query | Đạt |
| 6 | Evaluator Python tách generator Qwen, chỉ cộng claim hợp lệ và giữ chúng qua các vòng; [calibration](calibration.md) | Một phần |

Routing đơn cho câu hỏi trạng thái hoặc thứ hạng vì không cần fan-out. Câu hỏi kết hợp rõ ràng dùng orchestrator-workers; câu hỏi mơ hồ hoặc yêu cầu ghi dữ liệu trả escalate mà không gọi model. Router từ khóa là baseline có thể giải thích, không phải bộ phân loại ngữ nghĩa tổng quát.

So sánh đo trước đây trên 5 ca: single 4/5, 624 token; orchestrator 5/5, 802 token. Xem [O03 results](../O03/results.json). Không suy rộng mẫu nhỏ. Test mới chạy offline trên Python 3.12, không gọi GPU/Ollama. Timeout backend thật đang thiếu: log cũ có HTTP 404 thật và timeout giả lập, chưa có lượt Ollama quá hạn thật.

Chạy từ gốc: `python -B -m unittest G6.test_dod -v`.
