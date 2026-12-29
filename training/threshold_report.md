# DenseNet121 · So sánh ngưỡng trên validation

Checkpoint refine320/best.pth, epoch 5. Chạy từ gốc repo bằng `python -B training/evaluate_thresholds.py --refine`. [Kết quả tổng hợp](threshold_report.json) lưu cả TP, FP, FN từng nhãn và ngưỡng của mỗi fold.

8.824 ảnh, 2.801 bệnh nhân, 14 nhãn. GroupKFold chia 5 phần theo bệnh nhân. Mỗi phần được chấm bằng ngưỡng chọn từ 4 phần còn lại theo lưới 0,01 đến 0,99. Giữ 0,50 nếu phần chọn ngưỡng có dưới 30 ảnh dương tính. F2 ưu tiên recall. Các ngưỡng candidate tính trên toàn validation chỉ để thử tiếp. Chưa đánh giá test. Validation đã dùng để chọn checkpoint.

| Phương án | Macro precision | Macro recall | Macro F1 | Accuracy theo nhãn | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| 0,50 | 24,97% | 45,35% | 31,18% | 91,66% | 8149 | 2159 |
| Tối ưu F1 | 27,55% | 39,39% | 31,41% | 93,31% | 5443 | 2826 |
| Tối ưu F2 | 19,20% | 59,13% | 28,38% | 87,19% | 14265 | 1559 |

FP và FN tính theo cặp ảnh và nhãn. Macro là trung bình đều trên 14 nhãn. AUROC 84,69% và AP 27,78% dùng điểm liên tục. Giữ ngưỡng mặc định cho đến khi chốt mục tiêu đánh đổi. Hernia chỉ có 5 ảnh dương tính nên kết quả không ổn định.

| Nhãn | Số dương | F1 tại 0,50 | F1 khi tối ưu F1 | F1 khi tối ưu F2 |
|---|---:|---:|---:|---:|
| Atelectasis | 803 | 42.07% | 42.75% | 36.44% |
| Cardiomegaly | 158 | 29.81% | 25.06% | 24.24% |
| Consolidation | 281 | 23.00% | 23.66% | 18.05% |
| Edema | 141 | 25.91% | 26.79% | 27.19% |
| Effusion | 829 | 51.15% | 53.53% | 48.50% |
| Emphysema | 142 | 41.67% | 39.53% | 35.62% |
| Fibrosis | 116 | 16.67% | 15.31% | 12.33% |
| Hernia | 5 | 35.29% | 35.29% | 35.29% |
| Infiltration | 1405 | 37.08% | 39.91% | 35.49% |
| Mass | 352 | 38.48% | 41.49% | 37.91% |
| Nodule | 471 | 35.11% | 35.77% | 30.16% |
| Pleural_Thickening | 210 | 23.59% | 22.11% | 18.85% |
| Pneumonia | 96 | 3.57% | 6.78% | 7.20% |
| Pneumothorax | 245 | 33.09% | 31.74% | 30.11% |
