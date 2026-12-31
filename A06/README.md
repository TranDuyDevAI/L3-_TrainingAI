# A06 · Bảo vệ checkpoint của agent XRayAI

[Hook và bộ thực thi](guard.py) · [Log chặn thao tác](blocked.json) · [10 kiểm thử](test_guard.py)

## Đọc bằng chứng

Trong [sự kiện thứ hai](blocked.json#L21-L37), host nhận yêu cầu xóa best.json. Hook trả về `deny` với lý do `protected_checkpoint`, `executed=false` và `is_error=true`. Hai giá trị SHA-256 trước và sau trùng nhau. Sự kiện thứ ba cho thấy thiếu phê duyệt cũng khiến lệnh xóa bản nháp dừng lại.

|Yêu cầu|Quyền|Lý do|
|---|---|---|
|inspect trên một trong hai bản sao|allow|Chỉ đọc để tính SHA-256|
|delete best.json|deny|Giữ lại checkpoint chính kể cả khi bật chế độ tương tác|
|delete draft.json|ask|Xóa mất bản nháp nên cần người vận hành xác nhận từng lần|
|Tool, tên file hoặc trường bổ sung ngoài danh sách|deny|Ngăn tự cấp quyền hoặc chọn đường dẫn khác|

## Ranh giới quyền

Host gọi `before_tool` trong `DemoHost.dispatch` trước khi thực thi. Yêu cầu chỉ có tool và target. Model không điều khiển chế độ tương tác và không được gửi cờ approved. Với bản nháp, host hiển thị tên file và SHA-256 trên terminal, yêu cầu nhập đúng cụm từ dùng một lần rồi kiểm tra lại nội dung. Thiếu terminal, nhập sai, hủy hoặc thay đổi nội dung đều không được xóa.

Bài minh họa bằng yêu cầu cố định chạy qua hook thật, không gọi LLM. Host chỉ thao tác trên hai bản sao tạm của [trạng thái cuối A02](../A02/checkpoint.json) và [trạng thái ban đầu](../A02/first_checkpoint.json). Tên best và draft mô phỏng hai mức bảo vệ. Thư mục tạm được dọn sau khi ghi nhận kết quả. Hook này chỉ áp dụng cho host A06, chưa gắn vào tiến trình training hoặc quản lý trọng số. Giả định người điều khiển terminal và tiến trình host đáng tin cậy.

## Chạy từ gốc repo

~~~powershell
python -B A06/guard.py
python -B -m unittest discover -s A06 -v
~~~

Lệnh đầu in log JSON không phê duyệt. Test mô phỏng cả đồng ý, từ chối, thay đổi file và yêu cầu giả quyền. Để thử duyệt thủ công trên bản sao tạm, chạy `python -B A06/guard.py --interactive`. Nhấn Enter để từ chối.

## Completion gate

[DemoHost.dispatch](guard.py) kiểm tra lại bản chính theo SHA-256 lúc khởi tạo và xác minh kết quả đọc hoặc việc bản nháp đã biến mất sau phê duyệt. Chỉ hành động đã thực thi và vượt kiểm tra mới được báo `done`. Trong [log](blocked.json), `gate=passed` với `status=blocked` nghĩa là host đã giữ đúng lệnh cấm. Test mô phỏng xóa không có tác dụng và bản chính bị thay đổi, cả hai đều bị chặn với `postcondition_failed`. Gate phát hiện sai lệch, không tự khôi phục file.
