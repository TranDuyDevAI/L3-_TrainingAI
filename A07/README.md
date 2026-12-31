# A07 · Giao việc cho hai subagent XRayAI

[Log giao việc và kết quả](delegation.json) · [Code điều phối](delegate.py) · [Kiểm thử](test_delegate.py) · [Nguồn AUTO_320](../A01/snapshot.json)

Mục tiêu là tìm nguyên nhân dừng và xác định có lần thử nào vượt mốc Macro AP đã lưu hay không. Host Python tạo hai yêu cầu Qwen3:4b riêng qua Ollama. Mỗi agent chỉ nhận nhiệm vụ, phần dữ liệu cần thiết và schema của mình. Cả hai không có tool, quyền ghi hay lịch sử hội thoại chung. Chỉ host đọc snapshot và ghi log.

|Subagent|Nhiệm vụ và ngữ cảnh|Đầu ra JSON thực tế|
|---|---|---|
|stop_reader|Trích trạng thái dừng từ status và stale. Chỉ nhận plateau, budget hoặc failed làm đáp án.| `{"reason":"plateau"}` |
|trial_ranker|Chọn số thứ tự lượt có AP lớn nhất từ danh sách điểm có đánh số, bắt đầu từ 1.| `{"trial":3}` |

## Thứ tự thực thi

1. Host chia dữ liệu nguồn trước khi giao việc. Hai nhánh không sử dụng kết quả của nhau nên được gửi đồng thời qua hai luồng. Trong log, assignment ghi yêu cầu, answer ghi kết quả. start_ns và end_ns là thời điểm tương đối từ lúc bắt đầu phiên. Hai yêu cầu chồng thời gian tại host, chưa đo mức song song của GPU.
2. Sau khi cả hai trả về, host kiểm tra schema và đối chiếu kết quả với snapshot. join_ns đánh dấu thời điểm lấy đủ hai phản hồi. Lỗi ở một nhánh làm dừng phiên, không ghi đè log thành công cũ.
3. Host mới so sánh AP của lượt tốt nhất với mốc đương nhiệm. Lượt 3 đạt 27,6385%, thấp hơn 27,7773%. verified_result đề xuất giữ mốc hiện tại. Không chạy lại training.

## Lỗi phát hiện trong thử nghiệm

Khi đưa danh sách số thập phân dài, model từng chọn lượt 1. Host từ chối kết quả. Phiên bản hiện tại gắn chỉ số và đưa điểm nguyên bằng AP nhân 100.000 rồi làm tròn. Từ [M01](../M01/README.md), khi các AP khác nhau bị làm tròn thành cùng điểm, host tăng độ chính xác của điểm nguyên trước khi giao việc và vẫn kiểm tra theo AP gốc. Test wrong_rank tái hiện lỗi chọn nhầm.

## Chạy từ thư mục gốc

Lệnh đầu cần Ollama và qwen3:4b, cập nhật log khi thành công. Lệnh sau kiểm tra log và các tình huống giả lập ngoại tuyến.

~~~powershell
python -B A07/delegate.py
python -B -m unittest discover -s A07 -v
~~~

## Kiểm tra log dài trong tiến trình riêng

[Phân công và kết quả](audit.json) · [Worker và bộ xác minh](audit.py) · [24 lượt nguồn](../A03/runs.json) · [Test](test_audit.py)

Chạy `python -B A07/audit.py` từ gốc repo với Ollama. Host khởi tạo một tiến trình con, giới hạn 180 giây. Agent con đọc 8 nhóm log A03 (15 lượt Ollama và 9 lượt mô phỏng), mỗi nhóm 3 lượt trong một yêu cầu Qwen3:4b riêng. Tổng 11.152 token đầu vào qua 8 yêu cầu, mỗi yêu cầu có cửa sổ 4.096 token. Agent trả về lý do dừng theo thứ tự và số token, không chuyển lịch sử vào hội thoại chính.

Host dùng Python so sánh từng đáp án với `state.reason` gốc trước khi tổng hợp. Kết quả gồm 12 verified, 6 max_turns, 3 invalid_output và 3 deadline. Thiếu nhóm hoặc sai một lý do đều chặn kết quả. SHA-256 xác định file nguồn và PID phân biệt hai tiến trình.
