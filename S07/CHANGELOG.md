# Changelog · xray-preflight

## 1.0.0 — Đề xuất ngày 25/12/2026

- Thêm chủ sở hữu TranDuyDevAI, mốc rà soát 31/05/2027 và ngày ngừng dùng 30/06/2027 UTC.
- Chặn số thập phân chuyển thành vô cực khi đọc JSON, kể cả trường phụ. Trả mã 2 và không xuất quyết định. Các tích hợp truyền số ngoài phạm vi float cần sửa nguồn.
- Giữ nguyên mô tả kích hoạt, quyền chỉ đọc và giới hạn hai lần sửa. Không đổi cấu trúc kết quả hợp lệ.

## Trước khi đánh phiên bản

[Commit S06](https://github.com/TranDuyDevAI/L3-_TrainingAI/commit/2bc289ca9d780e040e80c6853cc0e271d6110684) có quy trình kiểm tra lại, chưa khai báo phiên bản trong metadata.
