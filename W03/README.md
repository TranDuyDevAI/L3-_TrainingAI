# W03 · Trợ lý phân luồng log XRayAI trên máy cá nhân

[CLI](app.py) · [Lượt chạy thật](demo.json) · [Tests](test_app.py) · [Routing](../W01/) · [Đánh giá](../W02/) · [Điều kiện vận hành](../W04/)

Bản thử local-v1 cho kỹ sư theo dõi training. Chủ sở hữu đề xuất TranDuyDevAI. Chỉ xử lý từng dòng log kỹ thuật đã khử định danh. Không nhập ảnh, hồ sơ, khóa hoặc thông tin bệnh nhân. Không sửa dữ liệu hay chạy train. Dùng Python 3.13, Ollama local và đúng digest Qwen3 4B đã ghi trong P02/round4 (tệp P02/xray/round4.json). Gemma chỉ cần cho --dual. Chạy từ gốc repo.

~~~powershell
'CUDA out of memory at step 45' | python -B -m W03.app
python -B -m W03.app --report
python -B -m unittest W01.test_router W02.test_evaluate W03.test_app
~~~

Demo nhận MEMORY và đề nghị kiểm tra GPU, 385 token trong 926 ms. Đối chiếu citation bằng SHA-256 của dòng UTF-8 không gồm xuống dòng. Kết quả chỉ mang tính gợi ý. Xuất hiện từ khóa chưa chứng minh log đúng nghĩa.

## Runbook

- SQLite tại data/workflow/runs.sqlite lưu kết quả mới nhất theo hash phiên bản, chế độ và đầu vào. Không lưu log thô trong DB. Kiểm tra status, trace, digest, thời gian và token bằng --report. Chỉ chạy một tác vụ tại một thời điểm.
- review chuyển kỹ sư xem lại. dead_letter là hàng đợi lỗi logic trong SQLite. Kiểm tra model và Ollama, sửa nguyên nhân rồi gửi lại cùng dòng với --replay. Chỉ thực hiện lại ca lỗi. Không lặp lại tác vụ đã thành công. Giữ đầu vào ở nguồn tin cậy để có thể replay. Tăng mã local-v1 khi đổi bản để tránh cache cũ.
- Tối đa ba lần thử lại lỗi tạm thời với backoff và jitter. Worker có giới hạn 60 giây. Hết hạn ngắt worker, không đảm bảo Ollama ngừng ngay yêu cầu đã nhận. Không tự chạy lại toàn workflow.
- Dừng nhận việc mới bằng cách tạo file trống data/workflow/STOP sau khi thư mục tồn tại. Đợi việc đang chạy kết thúc. Đổi tên STOP để mở lại. Đây là kiểm soát CLI, không phải sandbox.
- Nếu --dual suy giảm, bỏ cờ để quay về Qwen đơn. Nếu bản phát hành lỗi, giữ STOP, chuyển sang bản Git đã duyệt trong checkout riêng, chạy bộ test và demo trước khi mở lại. Bản đầu chưa có release production trước đó nên phương án dự phòng là phân loại thủ công.
- Mục tiêu thử nghiệm đề xuất là p95 dưới 10 giây, trung bình dưới 600 token/tác vụ và 99% yêu cầu có phản hồi hợp lệ. Chưa có dữ liệu dài hạn để xác nhận. Rà soát toàn bộ ca review và lấy mẫu 10% ca done, ghi phản hồi bằng trace ID và nhãn chuẩn. Đề xuất điều tra khi tỷ lệ đúng giảm trên 5 điểm phần trăm trên cùng tập chuẩn. Chưa tự động cảnh báo.
