# XRayAI · Tự đánh giá mục 5–7

[Host và schema](host.py) · [Kịch bản](demo.py) · [Payload và log](trace.json) · [6 kiểm thử](test_host.py)

Demo cục bộ dùng [snapshot AUTO_320](../A01/snapshot.json). Các khối assistant do kịch bản tạo. Python chạy tool thật và ghi SQLite trong thư mục tạm. Chưa gửi yêu cầu tới Claude API. Đây là ví dụ độc lập, không thay đổi agent Ollama hoặc checkpoint.

## 5 · AG03

[Payload tiếp theo](trace.json#L3-L63) giữ nguyên lượt assistant và ghép cả ba tool_result vào ngay một tin user, đúng tool_use_id. Hai lượt đọc thành công. Trang 99 được đưa vào chủ động để kiểm thử host, nhận is_error và hướng dẫn sửa. Host kiểm tra ID trước khi chạy. Test dùng barrier xác nhận hai lượt đọc có thể chạy đồng thời và một lỗi không làm mất kết quả khác.

## 6 · AG04 / PE11

[Phiên đọc](trace.json#L3-L112) chỉ có list_trials (hai ID dễ đọc mỗi trang, next_page) và get_trial (một điểm Macro AP). [Phiên ghi](trace.json#L113-L237) chỉ có bookmark_trial. Mỗi lần ghi bắt buộc có idempotency_key. SQLite giữ khóa duy nhất trong cùng cơ sở dữ liệu. Hai ID gọi khác nhau với cùng khóa và cùng trial cho một bản ghi. Đổi trial mà dùng lại khóa bị từ chối. Phiên chat không được cấp tool. Demo giới hạn ở ba lượt thử của snapshot hiện tại.

## 7 · PE11

**[Log 4 request và 10 ca bị chặn](pe11.json) · [Bộ gửi qua SDK](pe11.py) · [Kiểm thử](check_pe11.py)**

Host dùng cùng hàm payload cho cả hai model. Với auto, model được quyền chọn gọi tool hoặc trả lời trực tiếp. Với none, host tắt gọi tool. Mỗi tool có strict=true để ràng buộc đầu vào theo schema nếu model gọi tool. Hàm send chặn cấu hình ép gọi và các trường có thể ghi đè request trước khi gọi SDK.

|Model|auto + strict|none + strict|Bị chặn trước khi gửi|
|---|---|---|---|
|claude-opus-5-5|Đạt|Đạt|any, tool, strict=false, thiếu strict, extra_body|
|claude-sonnet-5-5|Đạt|Đạt|any, tool, strict=false, thiếu strict, extra_body|

SDK Anthropic 2.25.0 tạo POST /v1/messages. MockTransport đọc lại JSON đã được SDK tuần tự hóa, đối chiếu với payload đầu vào và trả phản hồi giả lập. Test kiểm tra trực tiếp nội dung request, không kiểm tra khả năng suy luận hay quyền truy cập model trên máy chủ Anthropic. File log chỉ chứa body thử nghiệm và kết quả chặn, không ghi header.

[Quy tắc tool choice](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) · [Strict tool use](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) · [Trả kết quả song song](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use)

Từ thư mục gốc, trong môi trường Python riêng, chạy kiểm tra ngoại tuyến sau khi cài thư viện.

~~~powershell
python -m pip install -r AG03/requirements-pe11.txt
python -B -m AG03.pe11
python -B -m unittest AG03.check_pe11 AG03.test_host -v
~~~

Lệnh tùy chọn `python -B -m AG03.pe11 --live` cần ANTHROPIC_API_KEY từ môi trường và quyền truy cập cả hai model. Lệnh gửi bốn yêu cầu có tính phí tới Anthropic và in tóm tắt phản hồi. Không thực thi tool được đề xuất. Kết quả live chưa có trong bài này.
