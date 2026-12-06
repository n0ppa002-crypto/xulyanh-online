"""Ứng dụng web cục bộ nhận ảnh tải lên và trả về ảnh đã xử lý."""

from __future__ import annotations

import base64
import math

import cv2
import numpy as np
from flask import Flask, jsonify, request, Response
from pathlib import Path

from image_enhancement import add_noise, edge_pratt_fom, quality_metrics, sobel_edges

PROJECT_ROOT = Path(__file__).resolve().parent
app = Flask(
    __name__,
    template_folder=str(PROJECT_ROOT / "templates"),
    static_folder=str(PROJECT_ROOT / "static"),
)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}


def _number(name: str, default: float, minimum: float, maximum: float) -> float:
    """Đọc và kiểm tra một tham số số học gửi từ biểu mẫu web."""
    try:
        value = float(request.form.get(name, default))
    except (TypeError, ValueError) as error:
        raise ValueError(f"Giá trị {name} không hợp lệ.") from error
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"Giá trị {name} phải nằm trong [{minimum}, {maximum}].")
    return value


def _encode_png(image: np.ndarray) -> str:
    """Mã hoá ảnh thành PNG dạng data URL để trình duyệt hiển thị trực tiếp."""
    success, data = cv2.imencode(".png", image)
    if not success:
        raise RuntimeError("Không thể mã hóa ảnh kết quả.")
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def _process(source: np.ndarray) -> np.ndarray:
    """Áp dụng các biến đổi điểm ảnh và lọc theo lựa chọn của người dùng."""
    result = source.copy()

    if request.form.get("noise_enabled") == "true":
        noise_type = request.form.get("noise_type", "gaussian")
        noise_sigma = _number("noise_sigma", 20, 0, 100)
        salt_probability = _number("salt_pepper_probability", 0.05, 0, 1)
        colored_noise = []
        for channel_index in range(result.shape[2]):
            rng = np.random.default_rng(2026 + channel_index)
            noisy_channel = add_noise(
                result[:, :, channel_index],
                noise_type,
                rng,
                sigma=noise_sigma,
                salt_pepper_probability=salt_probability,
            )
            colored_noise.append(noisy_channel)
        result = cv2.merge(colored_noise)

    if request.form.get("gamma_enabled") == "true":
        gamma = _number("gamma", 0.7, 0.1, 3)
        lut = np.rint(255 * (np.arange(256, dtype=np.float32) / 255) ** gamma)
        result = cv2.LUT(result, lut.astype(np.uint8))

    if request.form.get("contrast_enabled") == "true":
        contrast = _number("contrast", 1.3, 0, 3)
        brightness = _number("brightness", 0, -100, 100)
        result = np.clip(
            np.rint(result.astype(np.float32) * contrast + brightness), 0, 255
        ).astype(np.uint8)

    kernel_value = _number("kernel", 3, 3, 15)
    if not kernel_value.is_integer() or int(kernel_value) % 2 == 0:
        raise ValueError("Kích thước kernel phải là số lẻ từ 3 đến 15.")
    kernel = int(kernel_value)

    selected_filters = request.form.getlist("filter")
    if not selected_filters:
        selected_filters = ["none"]

    for filter_type in selected_filters:
        if filter_type == "mean":
            result = cv2.blur(result, (kernel, kernel))
        elif filter_type == "median":
            result = cv2.medianBlur(result, kernel)
        elif filter_type == "none":
            continue
        else:
            raise ValueError("Loại bộ lọc không được hỗ trợ.")
    return result


@app.get("/")
def home():
    """Trả về trang giao diện chính."""
    html = (PROJECT_ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    html = html.replace(
        "{{ url_for('static', filename='styles.css') }}",
        "/static/styles.css",
    )
    html = html.replace(
        "{{ url_for('static', filename='app.js') }}",
        "/static/app.js",
    )
    return Response(html, mimetype="text/html")


@app.post("/api/process")
def process_image():
    """Kiểm tra ảnh tải lên, xử lý ảnh và trả ảnh cùng các chỉ số chất lượng."""
    upload = request.files.get("image")
    if upload is None or not upload.filename:
        return jsonify(error="Hãy chọn ảnh cần xử lý."), 400
    extension = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        return jsonify(error="Chỉ hỗ trợ ảnh PNG, JPG, WEBP hoặc BMP."), 400

    encoded = np.frombuffer(upload.read(), dtype=np.uint8)
    source = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if source is None or source.size == 0:
        return jsonify(error="Tệp tải lên không phải ảnh hợp lệ."), 400
    height, width = source.shape[:2]
    if width * height > MAX_IMAGE_PIXELS:
        return jsonify(error="Ảnh quá lớn; giới hạn là 20 megapixel."), 413

    try:
        result = _process(source)
    except ValueError as error:
        return jsonify(error=str(error)), 400

    original_gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
    result_gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
    scores = quality_metrics(original_gray, result_gray)
    edge_scores = quality_metrics(sobel_edges(original_gray), sobel_edges(result_gray))
    original_edges = sobel_edges(original_gray)
    result_edges = sobel_edges(result_gray)
    metrics = {
        **scores,
        "mae": float(np.mean(np.abs(original_gray.astype(np.float64) - result_gray.astype(np.float64)))),
        "sobel_psnr_db": edge_scores["psnr_db"],
        "sobel_ssim": edge_scores["ssim"],
        "edge_fom": edge_pratt_fom(original_edges, result_edges),
    }
    return jsonify(
        original=_encode_png(source),
        result=_encode_png(result),
        edges=_encode_png(sobel_edges(result_gray)),
        width=width,
        height=height,
        metrics={
            name: value if math.isfinite(value) else None
            for name, value in metrics.items()
        },
    )


@app.errorhandler(413)
def request_too_large(_error):
    """Trả thông báo dễ hiểu khi tệp tải lên vượt giới hạn dung lượng."""
    return jsonify(error="Dung lượng ảnh tối đa là 16 MB."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
