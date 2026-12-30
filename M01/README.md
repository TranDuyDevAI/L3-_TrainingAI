# M01 · Hai phiên agent kiểm tra XRayAI

Hai phiên có ngữ cảnh riêng, cùng xuất phát từ [13d5587](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/13d5587). Cả hai chỉ đọc A07. Thời gian dưới đây do từng phiên ghi nhận ngày 30/12/2026, UTC+7.

|Phiên và branch|Worktree|Thời gian|File duy nhất thay đổi|Commit|
|---|---|---|---|---|
|[Kiểm thử](https://github.com/TranDuyDevAI/L3-_TrainingAI/tree/m01/tests/M01)|M01-tests|15:21:37–15:22:07|[test_decisions.py](test_decisions.py)|[5d11dc4](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/5d11dc4)|
|[Review API](https://github.com/TranDuyDevAI/L3-_TrainingAI/tree/m01/review/M01)|M01-review|15:21:43–15:22:27|[review.md](review.md)|[c6f16e6](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/c6f16e6)|

Hai phiên chạy đồng thời khoảng 24 giây. Phiên kiểm thử viết sáu test quyết định. Phiên review kiểm tra bốn tình huống biên với phản hồi giả lập. Hai danh sách file thay đổi không giao nhau.

## Sau khi gộp

Host gộp lần lượt [nhánh kiểm thử](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/ac40b46) và [nhánh review](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/7623145) vào main bằng hai merge commit, không có xung đột. 5 test A07 và 6 test mới đều đạt. Bản review mô tả code tại commit gốc.

Bước tích hợp bổ sung [test mô phỏng đúng quy tắc chọn điểm cao nhất](test_integration.py). Trước khi sửa, hai AP 0,500001 và 0,500002 đều thành 50000. Agent con chọn lượt 1 theo quy tắc hòa điểm, host đòi lượt 2 nên báo lỗi. [Host đã sửa](../A07/delegate.py) bằng cách tăng số chữ số khi hai AP khác nhau bị làm tròn thành cùng điểm. Nếu AP thực sự bằng nhau, lượt đầu vẫn thắng.

Kết quả cuối cùng đạt 12/12 test ngoại tuyến (5 A07, 7 M01). Các test kiểm tra logic điều phối với phản hồi giả lập và log sẵn có. Không chạy lại Ollama hay huấn luyện.

~~~powershell
git diff --name-only 13d5587 5d11dc4
git diff --name-only 13d5587 c6f16e6
python -B -m unittest discover -s A07 -v
python -B -m unittest discover -s M01 -v
~~~
