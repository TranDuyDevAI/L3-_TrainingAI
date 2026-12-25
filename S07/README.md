# S07 · Phân phối và vòng đời xray-preflight

[Skill](../.agents/skills/xray-preflight/SKILL.md) · [Changelog](CHANGELOG.md) · [Kiểm thử phiên bản](test_release.py)

Chủ sở hữu đề xuất là **TranDuyDevAI**, tài khoản quản lý repo. Bản **1.0.0** chờ review. Các mốc dưới đây là đề xuất của dự án.

- Trước khi merge, người review kiểm tra thay đổi xử lý JSON, kết quả bên dưới và các mốc vòng đời. Chủ sở hữu xử lý phản hồi và chạy lại các bộ kiểm thử sau khi sửa.
- Sau khi PR được duyệt và merge, chủ sở hữu gắn tag xray-preflight-v1.0.0 vào commit đã duyệt. Phân phối qua Git theo tag của cả repo vì script phụ thuộc G1/guard.py. Dùng Python có jsonschema. Cần thêm PyYAML để chạy kiểm thử S07.
- Đến 31/05/2027, rà soát quyền, các bên đang dùng và phiên bản thay thế. Thông báo kế hoạch qua changelog và PR chuyển đổi.
- Từ 30/06/2027 UTC, ngừng dùng bản này. Chủ sở hữu thay thế hoặc gỡ skill khỏi thư mục khám phá qua PR và giữ lại lịch sử Git. Hướng dẫn trong skill không tự vô hiệu hóa các bản sao đã tải.
- Nếu phát sinh lỗi sau merge, mở PR hoàn tác về bản đã kiểm tra trước đó, chạy lại S05 và S06. Khi quay về S06, giữ bước kiểm tra số hữu hạn ở nguồn hoặc tạm dừng xử lý vì S06 chưa chặn tràn số.

## Kết quả đánh giá cục bộ

| Phép thử | S06 trước thay đổi | Đề xuất 1.0.0 |
|---|---|---|
| Audit hợp lệ có trường phụ 1e999 hoặc -1e999 | Cả hai trả mã 0 | Cả hai trả mã 2, stdout rỗng |
| Trường phụ 1.25e2 | READY | READY |
| Kiểm tra metadata, số hữu hạn và tràn số | Chưa có bộ S07 | 3/3 nhóm đạt |
| Quyền và dữ liệu đầu vào S05 | — | 5/5 nhóm đạt |
| Vòng phản hồi S06 | — | 7/7 tình huống đạt |

Trình kiểm tra quick_validate.py xác nhận SKILL.md hợp lệ. Dấu gạch ngang nghĩa là không đo lại trên bản cũ trong lần so sánh này. Các kiểm thử dùng dữ liệu giả.

## Tái lập từ thư mục gốc

```powershell
python -B S07/test_release.py -v
python -B S05/test_runtime.py -v
python -B S06/demo.py
```
