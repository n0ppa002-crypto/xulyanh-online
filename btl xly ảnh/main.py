"""Chương trình dòng lệnh tạo ảnh so sánh và bảng chỉ số đánh giá."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray

from image_enhancement import (
    adjust_contrast,
    apply_gamma,
    mean_filter,
    median_filter,
    quality_metrics,
    sobel_edges,
)

GrayImage = NDArray[np.uint8]

METHODS = (
    ("original", "Ảnh gốc"),
    ("gamma", "Biến đổi gamma"),
    ("contrast", "Tăng tương phản"),
    ("mean", "Lọc trung bình"),
    ("median", "Lọc trung vị"),
    ("gamma_mean", "Gamma + trung bình"),
    ("contrast_median", "Tương phản + trung vị"),
)


def create_demo_image(size: int = 256) -> GrayImage:
    """Tạo ảnh mẫu có vùng chuyển sắc, hình khối và chữ để thử nghiệm."""
    gradient = np.tile(np.linspace(35, 205, size, dtype=np.uint8), (size, 1))
    image = gradient.copy()
    cv2.rectangle(image, (24, 35), (105, 120), 225, thickness=-1)
    cv2.rectangle(image, (42, 52), (87, 103), 65, thickness=-1)
    cv2.circle(image, (177, 82), 42, 245, thickness=-1)
    cv2.circle(image, (177, 82), 23, 90, thickness=-1)
    cv2.line(image, (20, 180), (230, 180), 15, thickness=5)
    cv2.putText(
        image,
        "SOBEL",
        (55, 235),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.9,
        245,
        thickness=2,
        lineType=cv2.LINE_AA,
    )
    return image


def load_grayscale_image(image_path: Path) -> GrayImage:
    """Đọc ảnh đầu vào thành ảnh xám để phép đo được nhất quán."""
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise FileNotFoundError(f"Không thể đọc ảnh: {image_path}")
    return image


def save_comparison(images: dict[str, GrayImage], output_path: Path) -> None:
    """Lưu ảnh ghép so sánh các phương pháp xử lý."""
    figure, axes = plt.subplots(2, 4, figsize=(14, 7))
    for axis, (key, title) in zip(axes.flat, METHODS):
        axis.imshow(images[key], cmap="gray", vmin=0, vmax=255)
        axis.set_title(title, fontsize=10)
        axis.axis("off")
    figure.suptitle("Nâng cao chất lượng ảnh trong miền không gian", fontsize=15)
    figure.tight_layout()
    figure.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.close(figure)


def save_sobel_comparison(images: dict[str, GrayImage], output_path: Path) -> None:
    """Lưu ảnh ghép các đường biên Sobel tương ứng với các phương pháp."""
    figure, axes = plt.subplots(2, 4, figsize=(14, 7))
    for axis, (key, title) in zip(axes.flat, METHODS):
        axis.imshow(sobel_edges(images[key]), cmap="gray", vmin=0, vmax=255)
        axis.set_title(f"Sobel: {title}", fontsize=10)
        axis.axis("off")
    figure.suptitle("So sánh đường biên bằng toán tử Sobel", fontsize=15)
    figure.tight_layout()
    figure.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.close(figure)


def save_metrics(images: dict[str, GrayImage], output_path: Path) -> None:
    """Tính và lưu các chỉ số chất lượng ảnh và đường biên ra tệp CSV."""
    reference_edges = sobel_edges(images["original"])
    columns = ("method", "mse", "psnr_db", "ssim", "sobel_mse", "sobel_psnr_db", "sobel_ssim")
    with output_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for key, title in METHODS:
            image_scores = quality_metrics(images["original"], images[key])
            edge_scores = quality_metrics(reference_edges, sobel_edges(images[key]))
            writer.writerow(
                {
                    "method": title,
                    **image_scores,
                    "sobel_mse": edge_scores["mse"],
                    "sobel_psnr_db": edge_scores["psnr_db"],
                    "sobel_ssim": edge_scores["ssim"],
                }
            )


def parse_arguments() -> argparse.Namespace:
    """Đọc các tuỳ chọn dòng lệnh như ảnh đầu vào, tham số xử lý và thư mục kết quả."""
    parser = argparse.ArgumentParser(
        description="So sánh gamma, tương phản, bộ lọc miền không gian và đường biên Sobel."
    )
    parser.add_argument("--image", type=Path, help="Đường dẫn ảnh; bỏ qua để dùng ảnh mẫu tự tạo.")
    parser.add_argument("--gamma", type=float, default=0.7, help="Giá trị gamma (> 0).")
    parser.add_argument("--contrast", type=float, default=1.3, help="Hệ số tương phản (>= 0).")
    parser.add_argument("--kernel", type=int, default=3, help="Kích thước kernel lọc lẻ từ 3 trở lên.")
    parser.add_argument("--output", type=Path, default=Path("ket_qua"), help="Thư mục lưu kết quả.")
    return parser.parse_args()


def main() -> None:
    """Chạy thử nghiệm, sau đó lưu ảnh so sánh và bảng số liệu."""
    arguments = parse_arguments()
    clean_image = (
        load_grayscale_image(arguments.image) if arguments.image else create_demo_image()
    )
    base_image = clean_image.copy()
    gamma_image = apply_gamma(base_image, arguments.gamma)
    contrast_image = adjust_contrast(base_image, arguments.contrast)
    images = {
        "original": base_image.copy(),
        "gamma": gamma_image,
        "contrast": contrast_image,
        "mean": mean_filter(base_image, arguments.kernel),
        "median": median_filter(base_image, arguments.kernel),
        "gamma_mean": mean_filter(gamma_image, arguments.kernel),
        "contrast_median": median_filter(contrast_image, arguments.kernel),
    }

    arguments.output.mkdir(parents=True, exist_ok=True)
    save_comparison(images, arguments.output / "so_sanh_anh.png")
    save_sobel_comparison(images, arguments.output / "so_sanh_sobel.png")
    save_metrics(images, arguments.output / "metrics.csv")

    output_for_console = str(arguments.output).encode("ascii", "backslashreplace").decode("ascii")
    print(f"Da luu ket qua tai: {output_for_console}")
    print(f"Kich thuoc anh: {clean_image.shape[1]}x{clean_image.shape[0]}")


if __name__ == "__main__":
    main()
