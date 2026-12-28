# T02 · MCP cho XRayAI

[Server](server.py) · [Client](client.py) · [Log](run.txt)

![Ảnh chụp trình duyệt hiển thị stdout của client](client.png)

Host là ứng dụng demo quản lý tiến trình và chọn thao tác. ClientSession thương lượng phiên bản và khả năng qua initialize, khám phá tool rồi gọi bằng JSON-RPC 2.0. Server dùng audit_nih của dự án để đọc metadata và chỉ trả số tổng hợp.

- Tool get_split_summary tính số ảnh và số bệnh nhân trùng giữa các tập.
- Resource xray://dataset/guide cung cấp định nghĩa số liệu tại URI cố định.
- Prompt review là mẫu yêu cầu trình bày kết quả để người dùng chọn.

Dùng stdio cho tiến trình con cục bộ. Streamable HTTP phù hợp khi nhiều máy kết nối dịch vụ từ xa và cần triển khai xác thực, TLS cùng phân quyền riêng. Demo chỉ dùng stdio, không cần sampling, roots hoặc elicitation.

Từ thư mục gốc, chuẩn bị ba tệp metadata như [T01](../T01/README.md), sau đó chạy trong môi trường Python 3.13 riêng.

~~~powershell
python -m pip install mcp==1.30.0
python -B -m T02.client
~~~

Client kiểm tra mốc NIH của dự án với 8.824 ảnh validation và 0 bệnh nhân trùng. Không đọc ảnh hoặc checkpoint.
