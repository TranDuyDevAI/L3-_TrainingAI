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
