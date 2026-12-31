# M03 · Phân xử hai đề xuất xếp hạng AUTO_320

**Người chịu trách nhiệm tích hợp** là [Lê Trần Duy (@TranDuyDevAI)](https://github.com/TranDuyDevAI), chủ repo XRayAI. Host Python đối chiếu bằng chứng và xuất quyết định. Việc thay đổi checkpoint nằm ngoài bài này.

[Đề xuất A](result.json#L19-L57) · [Đề xuất B](result.json#L58-L98) · [Quyết định cuối](result.json#L99) · [Nguồn AP gốc](../A01/snapshot.json) · [Code](reconcile.py) · [Test](test_reconcile.py)

## Hai worker có cùng nhiệm vụ

Chọn lượt có Macro AP cao nhất trong ba lượt thử, đếm từ 1. Hai yêu cầu Qwen3:4b qua Ollama được gửi đồng thời với ngữ cảnh tách biệt. Mỗi worker chỉ nhận một cách biểu diễn của cùng dãy AP. Dùng lại hai cách trình bày từ A07 và O03 để tái hiện bất đồng. Không truyền đáp án của worker này cho worker kia.

|Worker|Đầu vào|Đề xuất|AP gốc của lượt được chọn|Phân xử|
|---|---|---|---:|---|
|raw|AP thập phân|Lượt 1|27,579333%|Loại|
|scaled|Điểm nguyên kèm số thứ tự|Lượt 3|27,638477%|Chấp nhận|

Log lưu prompt, phản hồi và mốc thời gian tính bằng nano giây kể từ khi host bắt đầu. Hai khoảng gọi chồng nhau tại host, không suy ra GPU thực hiện hai phép suy luận đồng thời.

## Quyết định và lý do

Host lấy giá trị lớn nhất trên AP gốc trước khi làm tròn. Lượt 3 vượt lượt 1 khoảng 0,059144 điểm phần trăm và vượt lượt 2 (27,475755%). Vì vậy **lượt 3 thắng trong nhóm thử nghiệm**. Nếu AP bằng nhau, lấy lượt đầu. Host vẫn kiểm tra nguồn khi hai worker đồng ý, không ưu tiên worker cố định. Thiếu đầu ra hoặc giá trị không hợp lệ khiến phiên dừng.

So sánh riêng với mốc epoch 5 của AUTO_320 (27,777257%), lượt 3 thấp hơn 0,138780 điểm phần trăm. **Giữ mốc đang có** (`retain_incumbent`), phù hợp với [kết quả kiểm toán M02](../M02/result.json). Đây là phân tích log có sẵn, không huấn luyện lại.

## Xác minh từ gốc repo

Lệnh đầu kiểm tra ngoại tuyến bằng log đã lưu và các tình huống mô phỏng. Lệnh sau cần Ollama với qwen3:4b, in phiên mới ra terminal và giữ nguyên bằng chứng cũ. Kết quả hai worker có thể đồng thuận khi chạy lại.

~~~powershell
python -B -m unittest discover -s M03 -v
python -B -m M03.reconcile
~~~

6/6 test M03 đạt, gồm đối chiếu log, hai ngữ cảnh song song, đảo vai trò worker, cùng sai, hòa điểm và đầu vào bất hợp lệ.
