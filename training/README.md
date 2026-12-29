# Fine-tune DenseNet121 trên RTX 4070

Từ thư mục gốc, dùng môi trường CUDA của dự án và cài thêm PyYAML nếu thiếu.

~~~powershell
.\.venv\Scripts\python.exe -m pip install PyYAML==6.0.5
.\TRAIN_TRANSFER_320.bat --check
.\TRAIN_TRANSFER_320.bat
~~~

Nút mới chạy train_full.py --transfer với [config.yaml](config.yaml). Lần đầu cần trọng số ImageNet của torchvision và khoảng 8,86 GB cho cache ảnh xám 320×320. Chạy lại cùng cấu hình để tiếp tục từ epoch đã hoàn tất trong data/transfer320/last.pth. Giữ riêng kết quả 10 epoch ở data/full4070. Chạy trực tiếp train_full.py không có --transfer sẽ dùng chế độ cũ.

Fine-tune toàn bộ mạng với chuẩn hóa ImageNet, batch 24, AdamW, cosine LR từ 0.0003 xuống 0.000001 và Asymmetric Loss. Lấy mẫu thêm 10% trên 77.700 ảnh train thành 85.470 lượt mỗi epoch. Đánh giá trên 8.824 ảnh validation, giữ best.pth theo macro AP và dừng sau 6 epoch không cải thiện hoặc tối đa 30 epoch. So sánh macro AP và AUROC với lần trước vì hàm loss đã thay đổi.

Sau khi có best.pth, chạy kiểm tra ngưỡng trên validation bằng lệnh sau.

~~~powershell
.\.venv\Scripts\python.exe -B training/evaluate_thresholds.py --transfer
~~~

---

# XRayAI · DenseNet121 trên toàn bộ tập train

Trên máy đã cài môi trường ở phần pilot, nhấp đúp [TRAIN_4070.bat](../TRAIN_4070.bat) tại gốc repo. Chỉ mở một cửa sổ. Cắm nguồn, tắt chế độ sleep trong lúc train. [Mã huấn luyện](train_full.py) chạy từ đầu, không nạp model pilot. Cần CUDA RTX 4070 và các đường dẫn dữ liệu như hướng dẫn bên dưới.

- Terminal hiển thị tiến độ toàn lượt và từng giai đoạn, ảnh/giây, loss, LR, ETA và cảm biến GPU 0 từ nvidia-smi mỗi khoảng 2 giây. ETA toàn lượt dựa vào epoch trước. GPU và VRAM là số đo toàn thiết bị.
- Lần đầu chuyển 86.524 ảnh train và validation sang ảnh xám 224 × 224, cache cục bộ khoảng 4,34 GB trong data/full4070. Cần để trống ít nhất 6 GB. Cache chứa ảnh y tế, không chia sẻ. Nếu thay ảnh nguồn, chuyển toàn bộ thư mục kết quả cũ đến nơi lưu an toàn trước khi chạy mới.
- 10 epoch, mỗi epoch đi qua đủ 77.700 ảnh train (85.470 lượt, 2.671 batch với batch size 32), đánh giá 8.824 ảnh validation. Test giữ riêng. Augmentation chỉ cho train, xoay nhẹ, dịch và đổi tương phản. AdamW, cosine learning rate, BF16, BCE hiệu chỉnh trọng số dương sau khi lấy mẫu. Loss train có trọng số và loss validation không trọng số không so sánh trực tiếp.
- Sau mỗi epoch, data/full4070/last.pth lưu trạng thái model, optimizer, lịch learning rate và lịch sử. Nhấp lại file để tiếp tục sau epoch hoàn thành gần nhất. Epoch đang dở phải chạy lại. Nếu thiếu VRAM dùng lệnh bên dưới với batch 16.
- best.pth chọn theo macro Average Precision trên validation. metrics.json lưu cả AUROC, AP từng nhãn, accuracy theo từng nhãn và tỷ lệ ảnh đúng trọn bộ nhãn ở ngưỡng 0,5. Luôn đoán âm tính đạt 95,75% theo từng nhãn nhưng recall dương bằng 0. Không dùng con số này để kết luận hiệu quả chẩn đoán.
- Đã kiểm tra danh sách đủ ảnh và chạy thử resume trên 96 ảnh train, 64 ảnh validation, tách biệt trong data/smoke4070. Đã hoàn tất 10 epoch trên toàn bộ tập train.

```powershell
# Chỉ kiểm tra cấu hình
.\TRAIN_4070.bat --check
# Lệnh thay thế khi cần batch nhỏ hơn
.\.venv\Scripts\python.exe -u -B training/train_full.py --batch 16
```

## Kết quả 10 epoch và lựa chọn chạy tiếp

[Thống kê từng epoch và từng nhãn](validation_10.json) · [Mã kiểm tra ngưỡng](evaluate_thresholds.py)

10 epoch mất 49 phút 50 giây, chưa tính tạo cache. Trên 8.824 ảnh validation, macro AP cao nhất ở epoch 10 (0,2187). Macro AUROC cao nhất ở epoch 6 (0,8139), epoch 10 đạt 0,8092. Nạp lại best.pth cho macro AP khớp trong sai số 0,000001. Tập test chưa dùng.

| Quy tắc | Macro precision | Macro recall | Macro F1 | Accuracy từng nhãn | Đúng cả ảnh |
|---|---:|---:|---:|---:|---:|
| Luôn âm tính | 0% | 0% | 0% | 95,75% | 59,96% |
| Ngưỡng 0,5 | 22,20% | 28,71% | 23,40% | 94,10% | 51,43% |
| Ngưỡng theo nhãn, 5 nhóm | 20,48% | 35,17% | 25,12% | 92,05% | 43,36% |

Mỗi vòng chọn ngưỡng tối đa F1 với 4 nhóm bệnh nhân validation, chấm nhóm còn lại. Giữ 0,5 nếu có dưới 30 mẫu dương khi chọn ngưỡng. Trường hợp Hernia chỉ có 5 mẫu dương toàn validation. Các kết quả trên dùng để phát triển, vì chính validation đã chọn checkpoint. Chưa áp dụng ngưỡng mới làm mặc định. Không dùng chẩn đoán.

### Chạy tiếp có kiểm soát

- Nhấp đúp [CONTINUE_4070_30.bat](../CONTINUE_4070_30.bat) để tiếp tục từ last.pth của 10 epoch, dùng lại cache, khôi phục AdamW, bắt đầu lịch cosine mới từ 0,00005 về 0,000001 trong tối đa 20 epoch nữa. Giữ batch 32. Không mở hai lượt đồng thời.
- Dừng khi hết epoch 30 hoặc 4 epoch liên tiếp không tăng macro AP tốt nhất. Checkpoint tốt nhất ban đầu được giữ nếu lượt mới không cải thiện. Kết quả mới nằm riêng trong data/full4070_30. Nhấp lại cùng file để resume. TRAIN_4070.bat vẫn dành cho 10 epoch ban đầu.
- Kiểm tra trước bằng .\CONTINUE_4070_30.bat --check. Đánh giá bằng .\.venv\Scripts\python.exe training/evaluate_thresholds.py (thêm --extended cho lượt kéo dài). Đầu ra cục bộ là thresholds.json trong thư mục tương ứng.

## Cân bằng đa nhãn chỉ trên train

[Bộ lấy mẫu](balance.py) dùng toàn bộ ảnh gốc một lần và thêm 10% lượt lấy mẫu. Mỗi ảnh có nhãn bệnh nhận mức ưu tiên bằng nghịch đảo số ảnh của nhãn hiếm nhất trên ảnh đó. Hai lượt bốc thăm độc lập, mỗi lượt không hoàn lại, giới hạn mỗi ảnh tối đa 3 lần tính cả bản gốc. Các ảnh được xáo trộn và augmentation riêng từng lượt. Seed phụ thuộc epoch để tiếp tục được từ checkpoint.

Ví dụ đo ở epoch 1, seed 43. Cột cuối tính cả lượt lặp, không tăng số người bệnh.

| Nhãn | Ảnh gốc | Lượt sau cân bằng |
|---|---:|---:|
| Hernia | 136 | 388 |
| Pneumonia | 780 | 1.435 |
| Edema | 1.237 | 1.967 |
| Infiltration | 12.377 | 14.414 |
| No Finding | 45.209 | 45.209 |

Một ảnh có thể đóng góp vào nhiều hàng. Với mỗi nhãn, lấy tỷ lệ âm/dương sau lấy mẫu chia cho căn bậc hai tỷ lệ gốc, rồi giới hạn trọng số trong [1, 10]. Như vậy không áp dụng nguyên trọng số cũ lên ảnh đã được tăng tần suất. Theo dõi train_positives, sampled_positives và pos_weight trong metrics.json theo thứ tự LABELS. Dùng --check để xem cả 14 nhãn. Validation và test không được lấy mẫu lại. Hiệu quả cần được đánh giá trên validation.

Checkpoint cũ trước khi thêm bộ lấy mẫu không tương thích với phiên bản 2. Chương trình dừng nếu cấu hình không khớp. Chạy kiểm thử với python training/test_balance.py.

# XRayAI · Lần huấn luyện đầu trên RTX 4070 Laptop

[Chương trình](pilot.py) · [Kết quả tổng hợp](pilot_metrics.json)

DenseNet121 khởi tạo ngẫu nhiên, đầu vào ảnh xám 224 × 224, đầu ra 14 logits. Lấy mẫu từ các tập của audit_nih.py với seed 42. Có 1.000 ảnh train (953 bệnh nhân) và 256 ảnh validation (226 bệnh nhân), không trùng bệnh nhân. Không dùng ảnh test. Mọi ảnh được chuyển về một kênh và đưa về [-1, 1]. Mẫu No Finding có vector nhãn bằng 0.

AdamW, LR 0,0003, batch 8, BCEWithLogitsLoss, autocast BF16 khi train. Số đo thời gian gồm train và validation, không gồm khởi động và đọc dữ liệu.

| Epoch | Train loss | Validation loss | Macro AUROC | Macro AP | Giây |
|---|---:|---:|---:|---:|---:|
| 1 | 0,19981 | 0,16440 | 0,5919 | 0,0881 | 9,79 |
| 2 | 0,15988 | 0,16211 | 0,5661 | 0,0945 | 9,20 |
| 3 | 0,15678 | 0,16145 | 0,6424 | 0,1035 | 9,27 |

Checkpoint epoch 3 được chọn theo validation loss thấp nhất và nạp lại thành công. PyTorch cấp phát tối đa 859 MiB trên GPU, chưa tính bộ nhớ CUDA ngoài allocator. Loss của dự đoán cố định theo tỷ lệ dương từng nhãn trong train là 0,16181. Chênh lệch nhỏ trên một tập validation đã dùng để chọn checkpoint. Macro tính trên 13 nhãn vì Hernia không có mẫu dương trong validation. Kết quả chỉ kiểm tra đường train, không dùng chẩn đoán.

## Chạy lại trên Windows

Chạy từ gốc repo, dùng Python 3.13, driver NVIDIA phù hợp và Microsoft Visual C++ x64 runtime. Lần chạy đầu dùng runtime Microsoft có sẵn qua PATH riêng của tiến trình. Nếu gặp lỗi c10.dll, cài Microsoft Visual C++ Redistributable x64. Đặt 12 thư mục images_001/images tới images_012/images cạnh repo hoặc chỉ định thư mục cha qua NIH_ROOT. Đặt metadata và danh sách chia tập trong data/ như hướng dẫn ở README chính.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install scikit-learn==1.10.0 jsonschema==4.26.0 rich==14.2.0
.\.venv\Scripts\python.exe -u training/pilot.py
```

Script yêu cầu RTX 4070 tại cuda:0. Kết quả mỗi lần chạy nằm trong data/pilot-*/. Chỉ lưu trọng số tốt nhất, epoch và thứ tự nhãn trong best.pth, không lưu trạng thái optimizer. Kết quả có thể dao động giữa các lần chạy GPU.

## Thử nghiệm REFINE_320

Chạy `REFINE_320.bat --check` rồi mở `REFINE_320.bat` từ thư mục gốc. Cần giữ nguyên config.yaml, best.pth và metrics.json của transfer320. Chương trình dùng lại cache ảnh và các epoch đến mốc Macro AP tốt nhất, tạo AdamW mới với LR 0.00003, giảm một nửa sau mỗi hai epoch không cải thiện AP, tối thiểu 0.000001. Dừng sau 6 epoch không vượt AP tốt nhất. Giới hạn 30 epoch tính cả lịch sử được kế thừa.

Lần gốc đạt Macro AP 0.267808 ở epoch 4, giảm xuống 0.243302 ở epoch 10. Lần mới bắt đầu epoch 5, giữ nguyên 4 dòng đầu của lịch sử. Checkpoint mới và log nằm ở data/refine320. Nếu không cải thiện, best.pth vẫn giữ trọng số epoch 4. Chạy lại cùng nút để resume. Đánh giá ngưỡng với `python -B training/evaluate_thresholds.py --refine` trong môi trường train. Đây là đánh giá validation, chưa dùng test.

## AUTO_320 · Tự động tinh chỉnh trên validation

Chạy AUTO_320.bat khi REFINE_320 đã hoàn tất. Cần giữ nguyên thư mục data/refine320, cache transfer320 và các thư mục trial. Workflow chạy tuần tự, khóa một phiên trên Windows. Mỗi vòng nạp trọng số có Macro AP cao nhất, tạo AdamW mới và thử một bộ LR, tỉ lệ lấy mẫu thêm, weight decay trong [autotune.py](autotune.py). Mỗi vòng tối đa 3 epoch, số epoch đếm lại từ 1. Dùng validation, không dùng test để chọn cấu hình.

Giữ mọi cải thiện AP. Đặt lại bộ đếm khi AP tích lũy tăng ít nhất 0,001 so với mốc gần nhất. Dừng sau 3 vòng liên tiếp dưới mức này (plateau) hoặc hết 6 cấu hình (budget). Đây là giới hạn tìm kiếm, không chứng minh mô hình đã đạt tối ưu. Đánh giá cuối trên test riêng sau khi chốt cấu hình.

- Xem data/auto320/status.json để biết vòng, điểm tốt nhất, đường dẫn checkpoint và lý do dừng. Xem trial1.log, trial2.log... để theo dõi batch. Windows hiện hộp thoại khi dừng hoặc lỗi.
- Muốn tạm dừng, tạo file trống data/auto320/STOP không có phần mở rộng. Chờ trạng thái paused sau epoch. Đổi tên STOP rồi chạy lại AUTO_320.bat. Chương trình đọc lại các checkpoint và dựng lại bảng kết quả. Không chạy các launcher train khác cùng lúc.
- Kiểm tra trên tập nhỏ riêng sau khi có refine_smoke bằng lệnh python -B training/autotune.py --smoke trong môi trường train.

## AGENTS_320 · Vòng lặp có hai vai trò AI

Mở Ollama với qwen3:4b đã tải và chạy AGENTS_320.bat sau REFINE_320. Hai lượt gọi riêng đến Ollama cục bộ dùng chung mô hình, yêu cầu CPU cho suy luận. DenseNet dùng RTX 4070. Giữ nguyên cấu hình và kết quả nguồn trong thời gian chạy.

1. [Planner](../.agents/skills/xray-planner/SKILL.md) nhận chỉ số tổng hợp, các vòng AUTO_320 cũ cùng baseline nếu có, phản hồi trước và các lựa chọn còn lại. Python kiểm tra ID, ánh xạ sang LR, oversampling và weight decay trong [agents.py](agents.py). Không chạy mã do AI sinh.
2. Trainer nạp checkpoint tốt nhất, train tối đa 3 epoch và lưu log riêng.
3. [Reviewer](../.agents/skills/xray-reviewer/SKILL.md) đọc chỉ số validation theo epoch và chênh lệch với mốc tốt nhất. Host tự so AP và loại phản hồi trái chiều. Lời giải thích chỉ để tham khảo. Lỗi Ollama hoặc JSON sai làm vòng lặp dừng.
4. Host giữ checkpoint tốt nhất theo Macro AP. Dừng theo cùng quy tắc AUTO_320 sau 3 vòng không tăng tích lũy 0,001 hoặc 6 cấu hình. Windows báo khi kết thúc hoặc lỗi. Không có đánh giá trên test trong vòng lặp.

Trong data/agents320 xem status.json, plan1.json, trial1.log và trial1/review.json. Tạo STOP trong đó để tạm dừng sau epoch. Đổi tên STOP rồi mở lại launcher để tiếp tục. Kế hoạch và nhận xét được dùng lại khi đầu vào khớp. Để thử trên tập nhỏ có refine_smoke, chạy python -B training/autotune.py --agents --smoke trong môi trường train. Kết quả ở data/agents_smoke.

## TRAIN_AUGMENT_320 · Làm sạch dữ liệu và tăng cường ảnh

Chạy `TRAIN_AUGMENT_320.bat --check` để kiểm tra cache 320 hiện có. Mở `TRAIN_AUGMENT_320.bat` để fine-tune từ ImageNet theo config.yaml, ghi checkpoint vào data/augmented320 và resume từ last.pth của chính thư mục này. Đánh giá sau train bằng `python -B training/evaluate_thresholds.py --augment`. Không dùng lại trọng số đã học trên nhóm trùng từ các thí nghiệm cũ.

[Quy tắc](augmentation.py) so sánh SHA-256 của pixel grayscale đã resize. Dừng nếu ảnh đồng màu, báo số ảnh có khoảng sáng dưới 16. Trong train, giữ một ảnh nếu cùng pixel và cùng nhãn, bỏ toàn bộ nhóm nhãn mâu thuẫn hoặc có mặt trong validation. Chỉ lọc chỉ mục lấy mẫu, không sửa ảnh và không đọc pixel test. Chưa phát hiện ảnh gần trùng. Danh sách giữ lại được kiểm tra bằng hash khi resume.

Lần quét 320 ghi nhận 13 dòng lặp trong train, 4 nhóm mâu thuẫn nhãn và 1 nhóm chung với validation. Loại tổng cộng 18 dòng. Còn 77.682 ảnh, lấy mẫu thêm 10% thành 85.450 lượt, tối đa 3 lượt mỗi ảnh. Giữ nguyên 8.824 ảnh validation gồm 2 dòng lặp nội bộ. So sánh với lần cũ cần lưu ý thay đổi tập train.

Sau biến đổi hình học và tương phản cũ, mỗi ảnh train có 65% khả năng áp dụng gamma 0,88–1,12 và dịch độ sáng tối đa 0,035 trên thang 0–1. Xác suất thêm nhiễu Gaussian độc lập 25%, độ lệch chuẩn 0,012. Giữ hướng trái phải và chuẩn hóa ImageNet như cũ. Không tăng cường validation. Chỉnh POLICY trước khi bắt đầu thí nghiệm mới.

## REFINE_AUGMENT_320

Sau khi TRAIN_AUGMENT_320 hoàn thành, chạy REFINE_AUGMENT_320.bat để tinh chỉnh từ data/augmented320/best.pth. Giữ nguyên cache, danh sách lọc, augmentation và config.yaml. Chương trình kiểm tra cấu hình và hash danh sách ảnh trước khi nạp trọng số. AdamW mới có LR 0,00003, giảm một nửa sau 2 epoch không tăng Macro AP. Dừng sau 6 epoch không tăng hoặc đến epoch 30, tính cả lịch sử được kế thừa. Đầu ra riêng trong data/refine_augmented320. Chỉ mở lại khi tiến trình cũ đã thoát để resume từ last.pth. Đánh giá bằng python -B training/evaluate_thresholds.py --refine-augmented.
