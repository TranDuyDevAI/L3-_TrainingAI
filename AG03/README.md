# XRayAI · Tự đánh giá mục 5–7

[Host và schema](host.py) · [Kịch bản](demo.py) · [Payload và log](trace.json) · [6 kiểm thử](test_host.py)

Demo cục bộ dùng [snapshot AUTO_320](../A01/snapshot.json). Các khối assistant do kịch bản tạo. Python chạy tool thật và ghi SQLite trong thư mục tạm. Chưa gửi yêu cầu tới Claude API. Đây là ví dụ độc lập, không thay đổi agent Ollama hoặc checkpoint.

## 5 · AG03

[Payload tiếp theo](trace.json#L3-L63) giữ nguyên lượt assistant và ghép cả ba tool_result vào ngay một tin user, đúng tool_use_id. Hai lượt đọc thành công. Trang 99 được đưa vào chủ động để kiểm thử host, nhận is_error và hướng dẫn sửa. Host kiểm tra ID trước khi chạy. Test dùng barrier xác nhận hai lượt đọc có thể chạy đồng thời và một lỗi không làm mất kết quả khác.

## 6 · AG04 / PE11

[Phiên đọc](trace.json#L3-L112) chỉ có list_trials (hai ID dễ đọc mỗi trang, next_page) và get_trial (một điểm Macro AP). [Phiên ghi](trace.json#L113-L237) chỉ có bookmark_trial. Mỗi lần ghi bắt buộc có idempotency_key. SQLite giữ khóa duy nhất trong cùng cơ sở dữ liệu. Hai ID gọi khác nhau với cùng khóa và cùng trial cho một bản ghi. Đổi trial mà dùng lại khóa bị từ chối. Phiên chat không được cấp tool. Demo giới hạn ở ba lượt thử của snapshot hiện tại.

## 7 · PE11

Hàm payload luôn đặt strict=true trên các tool được khai báo, dùng auto khi có thể gọi và [none khi tắt](trace.json#L238). Không dùng any hoặc ép theo tên. Test tạo payload cho hai tên model trong đề bài. Đây là kiểm tra cấu hình ngoại tuyến, chưa xác minh model ID, quyền tài khoản hay khả năng máy chủ chấp nhận request.

Tài liệu Anthropic về [kết quả song song](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use), [tool choice](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) và [strict tool use](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).

Từ gốc repo với Python có jsonschema, chạy

~~~powershell
python -B -m AG03.demo
python -B -m unittest discover -s AG03 -v
~~~
