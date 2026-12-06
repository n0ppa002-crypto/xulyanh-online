# Báo cáo bài tập lớn

## Nâng cao chất lượng ảnh bằng biến đổi điểm ảnh và lọc trong miền không gian

**Môn học:** Xử lý ảnh và Thị giác máy tính  
**Sinh viên:** ................................................  
**Lớp:** ................................................  
**Giảng viên:** ................................................

## 1. Mục tiêu

- Khảo sát biến đổi gamma và tăng tương phản tuyến tính trên ảnh có nhiễu.
- So sánh lọc trung bình và lọc trung vị, cả khi lọc trực tiếp lẫn khi kết hợp với biến đổi điểm ảnh.
- Đánh giá chất lượng ảnh sau xử lý bằng MSE, PSNR, SSIM và xem ảnh hưởng tới đường biên bằng Sobel.

## 2. Cơ sở lý thuyết

### 2.1. Biến đổi gamma

Với ảnh xám có mức sáng chuẩn hóa `r` trong `[0, 1]`, biến đổi gamma là `s = r^gamma`. `gamma < 1` thường làm sáng vùng tối; `gamma > 1` thường làm tối ảnh. Trong chương trình, mức sáng đầu ra được đưa về `[0, 255]`.

### 2.2. Tăng tương phản tuyến tính

Phép biến đổi `g(x, y) = clip(alpha * f(x, y) + beta, 0, 255)` điều chỉnh tương phản bằng `alpha` và độ sáng bằng `beta`. Phần vượt miền biểu diễn được bão hòa về 0 hoặc 255.

### 2.3. Lọc trong miền không gian

- **Trung bình:** thay mỗi điểm ảnh bằng trung bình các giá trị trong lân cận kernel. Phương pháp đơn giản, có thể giảm nhiễu Gaussian nhưng thường làm mờ biên.
- **Trung vị:** thay mỗi điểm ảnh bằng trung vị của lân cận. Phương pháp này thường phù hợp với nhiễu muối tiêu và có xu hướng giữ biên tốt hơn lọc trung bình.

### 2.4. Sobel và chỉ số chất lượng

Sobel xấp xỉ đạo hàm theo hai hướng ngang/dọc; độ lớn gradient biểu diễn cường độ biên. MSE và PSNR đo sai khác điểm ảnh, còn SSIM so sánh cấu trúc cục bộ. Chương trình tính các chỉ số ảnh so với ảnh gốc và tính lại trên bản đồ Sobel so với Sobel của ảnh gốc.

## 3. Phương pháp thực nghiệm

1. Dùng ảnh demo dựng sẵn hoặc đọc ảnh của người dùng ở mức xám.
2. Tạo ảnh nhiễu Gaussian hoặc muối tiêu với seed cố định để tái lập.
3. Tạo các nhánh xử lý độc lập từ cùng ảnh nhiễu: gamma, tăng tương phản, lọc trung bình, lọc trung vị, gamma + trung bình, tương phản + trung vị.
4. Tính MSE, PSNR, SSIM giữa từng kết quả và ảnh tham chiếu không nhiễu.
5. Tính Sobel trên ảnh tham chiếu và từng kết quả; so sánh bản đồ biên trực quan và bằng cùng các chỉ số.

Tham số mặc định: gamma `0.7`, hệ số tương phản `1.3`, kernel `3 x 3`, độ lệch chuẩn Gaussian `20`, xác suất nhiễu muối tiêu `0.05`, seed `42`. Chương trình có thể đổi tham số qua dòng lệnh.

## 4. Kết quả

Bảng dưới đây là số đo chạy trên ảnh demo tổng hợp 256 x 256, không phải ảnh thực nghiệm của nhóm. Tham số: seed `42`, gamma `0.7`, tương phản `1.3`, kernel `3 x 3`; Gaussian có sigma `20`, muối tiêu có xác suất `0.05`. SSIM của Sobel được tính trên ảnh biên đã chuẩn hóa, so với Sobel của ảnh gốc. Có thể tái tạo bằng `python main.py --output ket_qua_demo` và `python main.py --noise salt-pepper --output ket_qua_muoi_tieu`.

### Nhiễu Gaussian

| Phương pháp | MSE ảnh | PSNR ảnh (dB) | SSIM ảnh | PSNR Sobel (dB) | SSIM Sobel |
|---|---:|---:|---:|---:|---:|
| Ảnh gốc | 0 | ∞ | 1.0000 | ∞ | 1.0000 |
| Ảnh có nhiễu | 383.34 | 22.29 | 0.2772 | 24.03 | 0.2163 |
| Biến đổi gamma | 953.32 | 18.34 | 0.2941 | 24.26 | 0.2291 |
| Tăng tương phản | 1647.94 | 15.96 | 0.2999 | 22.53 | 0.2536 |
| Lọc trung bình | 145.61 | 26.50 | 0.6830 | 27.14 | 0.4306 |
| Lọc trung vị | 87.20 | 28.73 | 0.6307 | 29.83 | 0.4083 |
| Gamma + trung bình | 758.85 | 19.33 | 0.6835 | 26.50 | 0.4595 |
| Tương phản + trung vị | 1353.01 | 16.82 | 0.5772 | 27.97 | 0.4198 |

### Nhiễu muối tiêu

| Phương pháp | MSE ảnh | PSNR ảnh (dB) | SSIM ảnh | PSNR Sobel (dB) | SSIM Sobel |
|---|---:|---:|---:|---:|---:|
| Ảnh gốc | 0 | ∞ | 1.0000 | ∞ | 1.0000 |
| Ảnh có nhiễu | 1020.95 | 18.04 | 0.2924 | 19.66 | 0.2291 |
| Biến đổi gamma | 1660.73 | 15.93 | 0.2768 | 19.59 | 0.2247 |
| Tăng tương phản | 2254.67 | 14.60 | 0.2911 | 19.04 | 0.2342 |
| Lọc trung bình | 225.97 | 24.59 | 0.5661 | 25.36 | 0.3636 |
| Lọc trung vị | 20.08 | 35.10 | 0.9933 | 38.50 | 0.9948 |
| Gamma + trung bình | 873.33 | 18.72 | 0.5363 | 24.80 | 0.3540 |
| Tương phản + trung vị | 1319.12 | 16.93 | 0.9557 | 33.73 | 0.9708 |

### Nhận xét

- Với nhiễu Gaussian, lọc trung vị đạt MSE thấp nhất và PSNR ảnh cao nhất trong các phương pháp so sánh. Lọc trung bình cho SSIM cao hơn lọc trung vị; gamma + trung bình còn nhỉnh hơn rất ít về SSIM (0.6835 so với 0.6830), nhưng PSNR thấp hơn nhiều do biến đổi độ sáng so với ảnh tham chiếu.
- Với nhiễu muối tiêu, lọc trung vị vượt trội: PSNR ảnh đạt 35.10 dB và SSIM 0.9933. Kết hợp tương phản + trung vị vẫn giảm đáng kể nhiễu nhưng sai khác cường độ lớn hơn so với ảnh gốc, nên PSNR thấp hơn lọc trung vị đơn thuần.
- Ở Sobel, lọc có thể làm yếu hoặc thay đổi biên cùng lúc với việc khử nhiễu. Với muối tiêu, median giữ bản đồ biên gần ảnh gốc nhất theo cả PSNR và SSIM. Với Gaussian, median có Sobel PSNR cao nhất, còn gamma + trung bình có Sobel SSIM cao nhất; cần xem cả hai chỉ số và ảnh trực quan.
- Kết quả chỉ đại diện cho ảnh demo tổng hợp cùng tham số trên. Khi nộp, nhóm nên chạy thêm ảnh thực phù hợp, chèn `so_sanh_anh.png` và `so_sanh_sobel.png` vào báo cáo, rồi nêu tên ảnh và tham số cụ thể.

## 5. Nhận xét và kết luận

Điền nhận xét dựa trên ảnh và `metrics.csv` do nhóm tạo: phương pháp nào giảm nhiễu tốt nhất theo loại nhiễu đã chọn; phương pháp nào giữ đường biên tốt hơn theo bản đồ Sobel; sự thay đổi gamma/tương phản ảnh hưởng ra sao tới các chỉ số và vùng sáng/tối. Không nên kết luận chỉ từ một chỉ số: lọc mạnh có thể giảm nhiễu nhưng đồng thời làm mờ chi tiết và đường biên.

## 6. Hạn chế và hướng phát triển

Thử nghiệm hiện tập trung trên ảnh xám và một kernel vuông; kết quả phụ thuộc nội dung ảnh, loại/mức nhiễu và kích thước kernel. Có thể mở rộng bằng nhiều ảnh thực, khảo sát kernel `3`, `5`, `7`, nhiều mức nhiễu, hoặc đánh giá thêm các phương pháp khử nhiễu khác.
