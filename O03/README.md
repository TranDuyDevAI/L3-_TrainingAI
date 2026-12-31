# O03 · Tổng hợp và đánh giá độc lập

**[Hàm tổng hợp và tiêu chí chấm](grader.py) · [Log trước và sau khi sửa](revision.json#L84) · [Điều phối từng vòng](../O01/controller.py) · [Kiểm thử giới hạn](test_revision.py)**

## Cùng một ca AUTO_320 trước và sau khi sửa

[Demo](revision.py) gọi Qwen3:4b qua Ollama ba lần, tổng 291 token. Vòng đầu bật raw_first_rank để tái hiện cách đọc AP thập phân cũ của A07. Vòng sau nhận phản hồi và dùng cách biểu diễn điểm nguyên có đánh số lượt. Hai vòng dùng cùng [snapshot](../A01/snapshot.json). Không gán sẵn câu trả lời. Trong luồng mặc định worker dùng điểm nguyên ngay từ đầu.

|Vòng|Phản hồi worker|Bản tổng hợp đã kiểm tra|Điểm|
|---|---|---|---|
|1|stop_reader trả plateau, trial_ranker chọn lượt 1|Chỉ giữ plateau vì lượt 1 không có AP cao nhất|30 + 0 + 7,5 = 37,5|
|2|Chỉ gọi lại trial_ranker, nhận lượt 3|Giữ plateau từ vòng đầu và bổ sung lượt 3|60 + 25 + 15 = 100|

Lượt 3 đạt AP 0,27638477, cao nhất trong ba lượt. Hàm check dùng nguồn để bác hoặc nhận câu trả lời. Hàm aggregate chỉ lấy trường đã duyệt từ worker. Xem result.rounds để đối chiếu replies, summary, rubric và feedback. Lần chạy này thay đổi cả phản hồi lẫn cách biểu diễn số nên chưa thể tách riêng tác động của từng yếu tố.

Từ gốc repo chạy `python -B -m O03.revision` để cập nhật revision.json. Nếu model trả lời đúng ngay thì dừng ở vòng đầu. Bài kiểm thử ngoại tuyến bao gồm trường hợp đáp án sai, dừng khi điểm không tăng và chạm trần 3 vòng.

[Rubric](grader.py) · [Vòng sửa](../O01/controller.py) · [Bộ ca](evaluate.py) · [Kết quả đo](results.json) · [Ca lỗi](../O02/failures.json) · [Test](test_suite.py)

## Tiêu chí

Bộ chấm Python đối chiếu từng trường với dữ liệu gốc, không nhận hội thoại của worker. Đáp án sai kiểu, sai giá trị hoặc thừa trường đều bị loại. Với AP bằng nhau chọn lượt đầu. Chỉ giữ phản hồi đúng và liên kết nguồn. Mỗi vòng chấm 60 điểm nhân tỷ lệ câu trả lời đúng trên số nhiệm vụ, 25 điểm khi đủ nhiệm vụ và 15 điểm nhân tỷ lệ có bằng chứng. Ngưỡng 95/100 buộc cả hai worker trả lời đúng với tuyến review.

Giữ nguyên phần đã đạt, chỉ gửi phản hồi cho worker chưa đạt. Dừng khi đạt ngưỡng, điểm không tăng, hết ngân sách hoặc đủ 3 vòng kể cả lần đầu. Kết quả thiếu được gắn partial hoặc escalate. [Trace corrected và no_progress](../O02/failures.json) minh họa cả hai hướng.

## Đối chứng Qwen3:4b qua Ollama

Mỗi phương án nhận cùng một ca. Đạt khi cả trạng thái và vị trí lượt tốt nhất khớp nhãn. Baseline dùng một prompt với AP gốc. Bộ điều phối chia câu hỏi, chuyển AP thành điểm nguyên theo A07 và kiểm chứng từng kết quả. Hai bên dùng temperature 0, seed 42 và cùng giới hạn mỗi ca.

|Phương án|Đúng|Lần gọi|Token|Đơn vị chi phí|Tổng thời gian|
|---|---:|---:|---:|---:|---:|
|Gọi đơn|4/5|5|624|711|4,266 giây|
|Điều phối|5/5|10|802|910|4,756 giây|

Chênh lệch nằm ở AUTO_320. Gọi đơn chọn lượt 1, điều phối chọn đúng lượt 3. Cả hai đạt bốn ca tổng hợp còn lại. Các phiên nằm trong giới hạn. Chi phí tăng 178 token và khoảng 0,49 giây để thêm một ca đúng.

[Thử nghiệm ban đầu](pilot.json) đạt 0/5 và 3/5. Sau đó đã làm rõ chỉ dẫn đọc status ở cả hai phương án và đo lại trên cùng bộ ca. Đây là bộ phát triển nhỏ đã dùng để điều chỉnh prompt. Chưa có holdout độc lập và chưa tách riêng tác động của đổi thang AP khỏi điều phối. Kết quả chỉ đo agent đọc log, không đo chất lượng chẩn đoán.

Chạy từ gốc repo. Lệnh đầu cập nhật results.json với Ollama, lệnh sau chấm lại trace và chạy test ngoại tuyến.

~~~powershell
python -B -m O03.evaluate
python -B -m unittest discover -s O03 -v
~~~
