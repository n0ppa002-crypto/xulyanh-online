"""Các phép tăng cường ảnh, tạo nhiễu và đo chất lượng dùng chung cho dự án."""

from __future__ import annotations

import math
from collections.abc import Mapping

import cv2
import numpy as np
from numpy.typing import NDArray

GrayImage = NDArray[np.uint8]


def _validate_image(image: GrayImage) -> None:
    """Đảm bảo đầu vào là ảnh xám uint8 hợp lệ trước khi xử lý."""
    if not isinstance(image, np.ndarray):
        raise TypeError("Ảnh đầu vào phải là mảng NumPy.")
    if image.ndim != 2 or image.size == 0:
        raise ValueError("Ảnh phải là ảnh xám không rỗng.")
    if image.dtype != np.uint8:
        raise TypeError("Ảnh phải dùng kiểu dữ liệu uint8.")


def apply_gamma(image: GrayImage, gamma: float) -> GrayImage:
    """Hiệu chỉnh độ sáng theo gamma; gamma nhỏ hơn 1 thường làm ảnh sáng hơn."""
    _validate_image(image)
    if not math.isfinite(gamma) or gamma <= 0:
        raise ValueError("Gamma phải là số hữu hạn lớn hơn 0.")

    lookup = np.rint(255 * (np.arange(256, dtype=np.float32) / 255) ** gamma)
    return cv2.LUT(image, lookup.astype(np.uint8))


def adjust_contrast(image: GrayImage, alpha: float, beta: float = 0) -> GrayImage:
    """Thay đổi tương phản (alpha) và độ sáng (beta), giới hạn mức xám trong 0–255."""
    _validate_image(image)
    if not math.isfinite(alpha) or alpha < 0:
        raise ValueError("Hệ số tương phản alpha phải là số hữu hạn không âm.")
    if not math.isfinite(beta):
        raise ValueError("Độ sáng beta phải là số hữu hạn.")

    adjusted = image.astype(np.float32) * alpha + beta
    return np.clip(np.rint(adjusted), 0, 255).astype(np.uint8)


def add_noise(
    image: GrayImage,
    noise_type: str,
    rng: np.random.Generator,
    *,
    sigma: float = 20,
    salt_pepper_probability: float = 0.05,
) -> GrayImage:
    """Thêm nhiễu Gaussian, muối tiêu, phấn hạt, Poisson hoặc đều."""
    _validate_image(image)

    if noise_type == "gaussian":
        if not math.isfinite(sigma) or sigma < 0:
            raise ValueError("Độ lệch chuẩn nhiễu Gaussian phải là số hữu hạn không âm.")
        noise = rng.normal(0, sigma, image.shape)
        return np.clip(image.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    if noise_type == "salt-pepper":
        if not 0 <= salt_pepper_probability <= 1:
            raise ValueError("Tỷ lệ nhiễu muối tiêu phải nằm trong khoảng 0 đến 1.")
        result = image.copy()
        random_values = rng.random(image.shape)
        result[random_values < salt_pepper_probability / 2] = 0
        result[random_values >= 1 - salt_pepper_probability / 2] = 255
        return result

    if noise_type == "speckle":
        if not math.isfinite(sigma) or sigma < 0:
            raise ValueError("Độ mạnh nhiễu phấn hạt phải là số hữu hạn không âm.")
        noise = rng.normal(0, sigma / 100, image.shape)
        result = image.astype(np.float32) * (1 + noise)
        return np.clip(np.rint(result), 0, 255).astype(np.uint8)

    if noise_type == "poisson":
        if not math.isfinite(sigma) or sigma < 0:
            raise ValueError("Tham số nhiễu Poisson phải là số hữu hạn không âm.")
        scaled = rng.poisson(image.astype(np.float32) * sigma / 255, image.shape)
        result = scaled * 255 / max(sigma, 1)
        return np.clip(np.rint(result), 0, 255).astype(np.uint8)

    if noise_type == "uniform":
        if not math.isfinite(sigma) or sigma < 0:
            raise ValueError("Biên độ nhiễu đều phải là số hữu hạn không âm.")
        noise = rng.uniform(-sigma, sigma, image.shape)
        return np.clip(image.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    raise ValueError(f"Loại nhiễu không được hỗ trợ: {noise_type}")


def mean_filter(image: GrayImage, kernel_size: int = 3) -> GrayImage:
    """Lọc trung bình để làm mượt ảnh và giảm nhiễu."""
    _validate_filter_size(kernel_size)
    _validate_image(image)
    return cv2.blur(image, (kernel_size, kernel_size))


def median_filter(image: GrayImage, kernel_size: int = 3) -> GrayImage:
    """Lọc trung vị, thường hiệu quả với nhiễu muối tiêu."""
    _validate_filter_size(kernel_size)
    _validate_image(image)
    return cv2.medianBlur(image, kernel_size)


def sobel_edges(image: GrayImage) -> GrayImage:
    """Tính độ lớn gradient Sobel để làm nổi bật các đường biên trong ảnh."""
    _validate_image(image)
    source = image.astype(np.float32)
    horizontal = cv2.Sobel(source, cv2.CV_32F, 1, 0, ksize=3)
    vertical = cv2.Sobel(source, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(horizontal, vertical)
    normalized = magnitude / (4 * 255 * math.sqrt(2))
    return np.clip(np.rint(normalized * 255), 0, 255).astype(np.uint8)


def edge_pratt_fom(reference: GrayImage, candidate: GrayImage) -> float:
    """Tính Pratt FOM để đo mức độ trùng và lệch vị trí của hai bản đồ biên."""
    _validate_image(reference)
    _validate_image(candidate)
    if reference.shape != candidate.shape:
        raise ValueError("Hai ảnh biên phải cùng kích thước.")

    reference_edges = reference >= 25
    candidate_edges = candidate >= 25
    reference_count = int(np.count_nonzero(reference_edges))
    candidate_count = int(np.count_nonzero(candidate_edges))
    if reference_count == 0 and candidate_count == 0:
        return 1.0
    if reference_count == 0 or candidate_count == 0:
        return 0.0

    candidate_binary = np.where(candidate_edges, 0, 1).astype(np.uint8)
    reference_binary = np.where(reference_edges, 0, 1).astype(np.uint8)
    candidate_distance = cv2.distanceTransform(candidate_binary, cv2.DIST_L2, 3)
    reference_distance = cv2.distanceTransform(reference_binary, cv2.DIST_L2, 3)

    reference_to_candidate = candidate_distance[reference_edges]
    candidate_to_reference = reference_distance[candidate_edges]
    reference_score = float(np.mean(1 / (1 + (reference_to_candidate / 9) ** 2)))
    candidate_score = float(np.mean(1 / (1 + (candidate_to_reference / 9) ** 2)))
    return float((reference_score + candidate_score) / 2)


def quality_metrics(reference: GrayImage, candidate: GrayImage) -> dict[str, float]:
    """Tính MSE, PSNR và SSIM để so sánh ảnh kết quả với ảnh tham chiếu."""
    _validate_image(reference)
    _validate_image(candidate)
    if reference.shape != candidate.shape:
        raise ValueError("Ảnh tham chiếu và ảnh cần so sánh phải cùng kích thước.")

    reference_float = reference.astype(np.float64)
    candidate_float = candidate.astype(np.float64)
    difference = reference_float - candidate_float
    mse = float(np.mean(difference**2))
    psnr = math.inf if mse == 0 else 10 * math.log10((255**2) / mse)

    mu_reference = cv2.GaussianBlur(reference_float, (11, 11), 1.5)
    mu_candidate = cv2.GaussianBlur(candidate_float, (11, 11), 1.5)
    reference_variance = cv2.GaussianBlur(reference_float**2, (11, 11), 1.5) - mu_reference**2
    candidate_variance = cv2.GaussianBlur(candidate_float**2, (11, 11), 1.5) - mu_candidate**2
    covariance = (
        cv2.GaussianBlur(reference_float * candidate_float, (11, 11), 1.5)
        - mu_reference * mu_candidate
    )
    c1 = (0.01 * 255) ** 2
    c2 = (0.03 * 255) ** 2
    ssim_map = (
        (2 * mu_reference * mu_candidate + c1)
        * (2 * covariance + c2)
        / (
            (mu_reference**2 + mu_candidate**2 + c1)
            * (reference_variance + candidate_variance + c2)
        )
    )

    return {"mse": mse, "psnr_db": psnr, "ssim": float(np.mean(ssim_map))}


def run_experiment(
    clean_image: GrayImage,
    *,
    noise_type: str,
    seed: int,
    sigma: float,
    salt_pepper_probability: float,
    gamma: float,
    contrast: float,
    kernel_size: int,
) -> Mapping[str, GrayImage]:
    """Tạo các phiên bản ảnh nhiễu, biến đổi và lọc để đưa lên bảng so sánh."""
    _validate_image(clean_image)
    noisy = add_noise(
        clean_image,
        noise_type,
        np.random.default_rng(seed),
        sigma=sigma,
        salt_pepper_probability=salt_pepper_probability,
    )
    gamma_image = apply_gamma(noisy, gamma)
    contrast_image = adjust_contrast(noisy, contrast)

    return {
        "original": clean_image.copy(),
        "noisy": noisy,
        "gamma": gamma_image,
        "contrast": contrast_image,
        "mean": mean_filter(noisy, kernel_size),
        "median": median_filter(noisy, kernel_size),
        "gamma_mean": mean_filter(gamma_image, kernel_size),
        "contrast_median": median_filter(contrast_image, kernel_size),
    }


def _validate_filter_size(kernel_size: int) -> None:
    """Chỉ chấp nhận kích thước cửa sổ lọc là số lẻ từ 3 trở lên."""
    if not isinstance(kernel_size, int) or kernel_size < 3 or kernel_size % 2 == 0:
        raise ValueError("Kích thước kernel lọc phải là số lẻ từ 3 trở lên.")
