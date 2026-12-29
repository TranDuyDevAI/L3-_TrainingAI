# A01 · Agent điều tra vì sao AUTO_320 dừng

[Mã vòng lặp](loop.py) · [Log dừng ở giới hạn](limit.json) · [Log hoàn tất](success.json) · [Kiểm thử](test_loop.py)

Mục tiêu là kiểm tra nguyên nhân dừng và xem có vòng nào vượt Macro AP tốt nhất. [Snapshot](snapshot.json) trích số liệu tổng hợp từ data/auto320/status.json. Không cần dữ liệu bệnh nhân hoặc chạy training.

Qwen3 4B chọn hành động qua JSON Schema của Ollama. Host cho chọn summary hoặc trials theo thứ tự bất kỳ, đưa kết quả vào facts cho lượt sau và chỉ mở finish khi đủ hai nguồn. Hai tool chỉ đọc hai phần của snapshot cố định và không nhận tham số. Host kiểm tra kết luận plateau, số vòng và điểm AP trước khi báo done. Nếu chưa đạt, host phản hồi lỗi trong ngân sách còn lại.

| Chạy thật | Điểm dừng | Bằng chứng |
|---|---|---|
| Giới hạn 1 lượt | partial / max_turns | 1 lượt, 108 token. Đã đọc summary, giữ kết quả dở dang |
| Mặc định | done / verified | 3 lượt, 506 token. AP cao nhất trong ba vòng là 27,64%, thấp hơn mốc 27,78% |

Mặc định 6 lượt, 12.000 token vào và ra, 180 giây. Host dự trù byte prompt cộng 128 cho định dạng, giới hạn tối đa 96 token sinh, rồi cộng usage thật. Dự trù đầu vào là ước lượng. Tiến trình con có timeout theo thời gian còn lại. Không tự retry khi gặp lỗi.

Ollama trả done_reason. Với stop, host ánh xạ hành động đọc sang tool_use và finish sang end_turn. length hoặc max_tokens dừng trước khi parse. refusal, pause_turn và stop_sequence trả partial kèm lý do, cần người vận hành xem lại. Giá trị lạ trả unknown_stop. Không tự diễn giải từ chối bằng văn bản. Test mô phỏng các nhánh hiếm, gọi lặp ba lần và A→B→A. Hai log trên dùng Ollama thật.

Từ gốc repo, cài sẵn qwen3:4b trên Ollama và chạy bằng Python 3.13.

~~~powershell
python -B A01/loop.py
python -B -m unittest discover -s A01 -v
~~~

Lệnh đầu tạo lại hai log. Lệnh sau chạy ngoại tuyến.
