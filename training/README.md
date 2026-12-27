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
.\.venv\Scripts\python.exe -m pip install scikit-learn==1.10.0 jsonschema==4.26.0
.\.venv\Scripts\python.exe -u training/pilot.py
```

Script yêu cầu RTX 4070 tại cuda:0. Kết quả mỗi lần chạy nằm trong data/pilot-*/. Chỉ lưu trọng số tốt nhất, epoch và thứ tự nhãn trong best.pth, không lưu trạng thái optimizer. Kết quả có thể dao động giữa các lần chạy GPU.
