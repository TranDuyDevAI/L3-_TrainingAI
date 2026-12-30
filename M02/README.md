# M02 · Kiểm toán quyết định AUTO_320

**[Bản giao việc XR-320-01](contract.md)** · **[Phản hồi agent con và bằng chứng](result.json)** · [Mã kiểm chứng](verify.py) · [Kiểm thử](test_verify.py)

Điều phối viên chốt [bản giao việc trước khi chạy](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/a922b321b9e1d52b5e15e9bb73cf983a601b2641). Phiên audit320 nhận đường dẫn hợp đồng và hướng dẫn mở repo trong ngữ cảnh riêng. Agent chỉ đọc dữ liệu, tự tính kết quả rồi trả JSON. Điều phối viên lưu phản hồi và kiểm chứng lại độc lập.

|Bằng chứng|Kết quả|
|---|---|
|[Snapshot A01](../A01/snapshot.json), trials[2]|Lượt 3 cao nhất, Macro AP 27,638477%|
|summary.best_ap tại epoch 5|27,777257%|
|Chênh lệch so với mốc|−0,138780 điểm phần trăm|
|[Quyết định A05](../A05/memory.json)|retain_incumbent, cả 8 trường khớp|

verified nghĩa là bản ghi A05 khớp snapshot. Đây là kiểm tra dữ liệu đã lưu, không chạy huấn luyện hay đánh giá lại trên ảnh.

## Tái hiện

Chạy từ gốc repo. Hai SHA-256 trong evidence được tính trên byte gốc của bản Windows dùng CRLF. Khi Git checkout dạng LF, chương trình tái tạo CRLF trong bộ nhớ cho cả hai file trước khi kiểm tra, giữ nguyên file trên đĩa.

~~~powershell
python -B M02/verify.py
python -B -m unittest discover -s M02 -v
~~~

Kết quả verified và 5/5 test đạt. Các ca kiểm tra gồm phản hồi thực, quyết định sai, bằng chứng bị sửa, AP không hợp lệ và phản hồi blocked.
