# Nâng cao chất lượng ảnh trong miền không gian

Bài tập lớn môn Xử lý ảnh và Thị giác máy tính: kết hợp biến đổi điểm ảnh (gamma, tăng tương phản) với lọc trung bình/trung vị, sau đó đánh giá chất lượng ảnh và ảnh hưởng đến đường biên bằng Sobel. Yêu cầu Python 3.10 trở lên.

## Cài đặt

Windows, tại thư mục dự án:

```powershell
python -m pip install -r requirements.txt
```

## Chạy thử

Khởi động giao diện web để tải ảnh, kéo-thả, bật/tắt gamma và tương phản, chọn bộ lọc và xem Sobel:

```powershell
python app.py
```

Sau đó mở [http://127.0.0.1:5000](http://127.0.0.1:5000). Có thể chọn một hoặc nhiều ảnh cùng lúc; hàng ảnh nhỏ bên dưới khung xem cho phép chuyển ảnh gốc đang xử lý. Khi đổi sang ảnh khác, các tuỳ chỉnh được áp dụng lại và các chỉ số bên dưới tự cập nhật. Ảnh được tự co vừa khung xem trước, giữ đúng tỷ lệ và không cắt; số pixel hiển thị lấy trực tiếp từ ảnh tải lên. Ảnh màu được giữ nguyên; các chỉ số được tính trên ảnh xám. Ứng dụng chấp nhận PNG, JPG, WEBP, BMP tối đa 16 MB và không lưu ảnh tải lên vào đĩa.

Trong mục “Lọc miền không gian”, có thể tạo nhiễu Gaussian, muối tiêu, phấn hạt (speckle), Poisson hoặc nhiễu đều trước khi áp dụng gamma, tương phản và bộ lọc trung bình/trung vị. Chỉ số PSNR, SSIM và MSE được tính so với ảnh gốc đang được chọn.

Với ảnh đã có nhiễu, tải ảnh đó lên rồi chọn lọc trung bình hoặc trung vị (chọn bộ lọc “Không lọc” thì ảnh kết quả vẫn như ảnh đầu vào). Các chỉ số đánh giá được tính trực tiếp so với ảnh gốc đã tải lên.

## Chạy CLI

Không cần ảnh đầu vào: chương trình tự tạo ảnh demo, áp dụng gamma, tương phản và lọc rồi ghi kết quả vào `ket_qua`:

```powershell
python main.py
```

Thử với ảnh của bạn:

```powershell
python main.py --image "du_lieu\anh_goc.jpg" --gamma 0.7 --contrast 1.3 --kernel 3 --output ket_qua_demo
```

Ảnh đầu vào được đọc dưới dạng ảnh xám để phép đo PSNR, SSIM và Sobel nhất quán. Các tùy chọn `--gamma`, `--contrast` và `--kernel` cho phép khảo sát tham số; kernel phải là số lẻ từ 3 trở lên.

## Tệp kết quả

- `so_sanh_anh.png`: ảnh gốc, gamma, tương phản, lọc trung bình/trung vị và hai phương pháp kết hợp.
- `so_sanh_sobel.png`: ảnh biên Sobel của cùng bảy biến thể.
- `metrics.csv`: MSE, PSNR, SSIM của ảnh và của bản đồ Sobel so với ảnh/bản đồ ảnh gốc.

Bộ kết quả demo `ket_qua_demo` được tạo sẵn để đối chiếu nhanh. Báo cáo giải thích số liệu trong `REPORT.md`.

MSE nhỏ hơn, PSNR lớn hơn và SSIM gần 1 thường biểu thị ảnh gần ảnh tham chiếu hơn. Các phép đo trên bản đồ Sobel cho thấy nhiễu và lọc làm thay đổi cường độ/độ sắc của biên ra sao; cần đối chiếu thêm ảnh trực quan vì làm trơn quá mức có thể làm yếu biên dù nhiễu giảm.

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

## Cấu trúc

- `main.py`: CLI, tạo ảnh demo, ghi ảnh so sánh và bảng chỉ số.
- `app.py`: Flask web app, xử lý ảnh tải lên và trả kết quả.
- `templates\index.html`, `static\styles.css`, `static\app.js`: giao diện tương tác.
- `image_enhancement.py`: phép biến đổi điểm ảnh, lọc, Sobel và đo chất lượng.
- `tests\test_image_enhancement.py`: kiểm thử các phép xử lý và điều kiện đầu vào.
- `REPORT.md`: cơ sở lý thuyết, phương pháp và hướng dẫn trình bày kết quả.

## Luồng hoạt động của chương trình

- **Giao diện web:** `templates\index.html` tạo bố cục; `static\styles.css` định dạng giao diện; `static\app.js` nhận thao tác tải ảnh, gửi ảnh và tuỳ chọn lên máy chủ, rồi cập nhật ảnh kết quả. Bấm vào ảnh xem trước để mở ảnh lớn; nhấn Escape hoặc nút × để đóng.
- **Xử lý trên web:** `app.py` nhận ảnh, kiểm tra dữ liệu, áp dụng các tuỳ chọn và trả ảnh cùng chỉ số về trình duyệt.
- **Các phép xử lý dùng chung:** `image_enhancement.py` chứa gamma, tăng tương phản, lọc trung bình/trung vị, Sobel và cách tính MSE/PSNR/SSIM.
- **Chạy dòng lệnh:** `main.py` lấy ảnh mẫu hoặc ảnh người dùng, gọi các phép xử lý, rồi lưu ảnh so sánh và `metrics.csv`.
- **Kiểm thử:** `tests\test_image_enhancement.py` xác nhận các phép xử lý và chỉ số hoạt động đúng.
