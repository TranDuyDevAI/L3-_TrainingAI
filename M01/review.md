# M01 · Rà soát API giữa host và subagent của A07

**Phát hiện chính.** Host có thể bác câu trả lời đúng theo chỉ dẫn của `trial_ranker`. Khi hai AP khác nhau cùng làm tròn thành 50000, subagent phải chọn trial đầu tiên. Host lại kiểm tra theo AP gốc và có thể yêu cầu trial thứ hai. Khi đó XRayAI không nhận được quyết định từ lượt chạy này.

## Hợp đồng hiện tại

[Host chia việc](../A07/delegate.py#L14-L31) thành hai gói gồm `task`, `context` và `output_schema`. Mỗi gói chỉ cho phép một trường trả về.

| Subagent | Dữ liệu nhận | Kết quả hợp lệ |
| --- | --- | --- |
| `stop_reader` | `status`, `stale` | `reason` là một trong ba chuỗi `plateau`, `budget`, `failed` |
| `trial_ranker` | Danh sách số thứ tự và điểm `round(ap * 100000)` | `trial` là số nguyên từ 1 đến số trial, chọn điểm cao nhất và ưu tiên vị trí đầu nếu hòa |

[`infer`](../A07/delegate.py#L34-L44) gửi POST đến Ollama cục bộ tại `/api/generate` với schema trong `format`, tắt streaming và đặt timeout 90 giây. Hàm yêu cầu `done_reason == "stop"` rồi giải mã JSON trong `response`.

[`worker`](../A07/delegate.py#L47-L55) kiểm tra khóa, kiểu và tập giá trị. [`run`](../A07/delegate.py#L58-L77) dùng hai luồng, đối chiếu kết quả với nguồn rồi trả về dấu vết từng nhánh và `verified_result`. Chỉ khi AP vượt `best_ap` thì host đề xuất xem xét ứng viên. Lỗi ở một nhánh khiến cả lượt chạy dừng mà không trả kết quả tổng hợp.

## Kiểm tra ngoại tuyến

Đã gọi `run(data, call=...)` với hàm giả lập, `status="plateau"`, `stale=1`, `best_ap=0.5` và `reason="plateau"`. Các ca này kiểm tra logic Python, chưa kiểm tra Ollama hay thời gian suy luận thực tế.

| AP gốc | Giá trị `trial` giả lập | Kết quả quan sát |
| --- | --- | --- |
| `[0.5, 0.5]` | `1` | `retain_incumbent` |
| `[0.5, 0.5]` | `True` | `Invalid subagent output` |
| `[0.500001, 0.500002]` | `1` | `Subagent answer contradicts source` |
| `[0.500001, 0.500002]` | `2` | `review_candidate` |

**Đề xuất cho XRayAI.** Giữ quy tắc chọn AP gốc cao nhất. Truyền AP gốc cho subagent và cập nhật chỉ dẫn xếp hạng để hai bên cùng dùng một thước đo. Giữ hai ca hòa thật và hòa do làm tròn làm kiểm thử hồi quy.
