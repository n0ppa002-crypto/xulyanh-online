(() => {
  // JavaScript điều khiển giao diện: tải ảnh, gửi tuỳ chọn xử lý và cập nhật kết quả.
  const $ = (selector) => document.querySelector(selector);
  const input = $("#image-input");
  const dropzone = $("#dropzone");
  const originalImage = $("#original-image");
  const resultImage = $("#result-image");
  const zoomDialog = $("#image-zoom");
  const zoomedImage = $("#zoomed-image");
  const controls = [...document.querySelectorAll(".controls input:not(#image-input), .controls select")];
  const filters = [...document.querySelectorAll('input[name="filter"]')];
  const getSelectedFilters = () => filters.filter((filter) => filter.checked && filter.value !== "none");
  let file = null;
  let files = [];
  const objectUrls = new Map();
  let current = null;
  let sequence = 0;
  let timer = null;
  let edgesVisible = false;

  // Mở ảnh đang bấm trong hộp thoại để xem chi tiết, không thay đổi ảnh gốc/kết quả.
  function openImageZoom(image) {
    if (image.hidden || !image.src) return;
    zoomedImage.src = image.src;
    zoomedImage.alt = image.alt;
    $("#zoom-caption").textContent = image.alt;
    zoomDialog.showModal();
  }

  [originalImage, resultImage].forEach((image) => {
    image.addEventListener("click", () => openImageZoom(image));
    image.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openImageZoom(image);
      }
    });
  });
  $(".image-zoom-close").addEventListener("click", () => zoomDialog.close());
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && zoomDialog.open) zoomDialog.close();
  });
  zoomDialog.addEventListener("click", (event) => {
    if (event.target === zoomDialog) zoomDialog.close();
  });
  zoomDialog.addEventListener("close", () => {
    zoomedImage.removeAttribute("src");
  });

  // Hiển thị trạng thái chung phía dưới giao diện.
  function setStatus(message, state = "") {
    $("#status").textContent = message;
    $(".status-line").classList.toggle("busy", state === "busy");
    $(".status-line").classList.toggle("error-state", state === "error");
  }

  function setMetrics(metrics) {
    // Đưa các chỉ số API trả về lên khu vực đánh giá bên dưới ảnh.
    const show = (value, digits) => value === null || !Number.isFinite(value) ? "∞" : value.toFixed(digits);
    $("#psnr").innerHTML = `${show(metrics.psnr_db, 2)} <small>dB</small>`;
    $("#ssim").textContent = show(metrics.ssim, 4);
    $("#mse").textContent = Number(metrics.mse).toLocaleString("vi-VN", { maximumFractionDigits: 2 });
    $("#mae").textContent = show(metrics.mae, 2);
    $("#sobel-ssim").textContent = show(metrics.sobel_ssim, 4);
    $("#edge-fom").textContent = show(metrics.edge_fom, 4);
  }

  function updateAvailability() {
    // Chỉ bật các nút chỉnh ảnh sau khi có ảnh; thanh trượt chỉ bật khi cần dùng.
    controls.forEach((control) => { control.disabled = !file; });
    $("#gamma").disabled = !file || !$("#gamma-enabled").checked;
    $("#contrast").disabled = !file || !$("#contrast-enabled").checked;
    $("#kernel").disabled = !file || getSelectedFilters().length === 0;
    $("#noise-enabled").disabled = !file;
    $("#noise-type").disabled = !file || !$("#noise-enabled").checked;
    $("#noise-sigma").disabled = !file || !$("#noise-enabled").checked || $("#noise-type").value === "salt-pepper";
    $("#salt-pepper-probability").disabled = !file || !$("#noise-enabled").checked || $("#noise-type").value !== "salt-pepper";
  }

  function requestProcess() {
    if (!file) return;
    // Gửi ảnh và toàn bộ tuỳ chọn lên Flask; mã request tránh hiện kết quả cũ hơn.
    const requestId = ++sequence;
    const data = new FormData();
    data.append("image", file);
    data.append("gamma_enabled", String($("#gamma-enabled").checked));
    data.append("gamma", $("#gamma").value);
    data.append("contrast_enabled", String($("#contrast-enabled").checked));
    data.append("contrast", $("#contrast").value);
    data.append("noise_enabled", String($("#noise-enabled").checked));
    data.append("noise_type", $("#noise-type").value);
    data.append("noise_sigma", $("#noise-sigma").value);
    data.append("salt_pepper_probability", $("#salt-pepper-probability").value);

    const selectedFilters = getSelectedFilters();
    if (selectedFilters.length === 0) {
      data.append("filter", "none");
    } else {
      selectedFilters.forEach((filter) => data.append("filter", filter.value));
    }
    data.append("kernel", $("#kernel").value);
    $("#error").hidden = true;
    $("#result-state").textContent = "ĐANG XỬ LÝ";
    setStatus("Đang xử lý ảnh…", "busy");
    fetch("/api/process", { method: "POST", body: data })
      .then(async (response) => {
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || "Không thể xử lý ảnh.");
        return payload;
      })
      .then((payload) => {
        if (requestId !== sequence) return;
        current = payload;
        originalImage.src = payload.original;
        resultImage.src = edgesVisible ? payload.edges : payload.result;
        originalImage.hidden = resultImage.hidden = false;
        $("#original-stage .placeholder").hidden = true;
        $("#result-stage .placeholder").hidden = true;
        $("#original-stage .stage-hint").hidden = true;
        $("#result-stage .stage-hint").hidden = true;
        const dimensions = `${payload.width} × ${payload.height} px`;
        $("#dimensions").textContent = dimensions;
        $("#result-dimensions").textContent = dimensions;
        $("#file-size").textContent = dimensions;
        $("#original-caption").textContent = file.name;
        $("#result-caption").textContent = edgesVisible ? "Bản đồ biên Sobel" : `Đã xử lý · ${file.name}`;
        $("#result-title").textContent = edgesVisible ? "ĐƯỜNG BIÊN SOBEL" : "KẾT QUẢ";
        $("#result-state").textContent = "● ĐÃ CẬP NHẬT";
        $("#result-badge").textContent = edgesVisible ? "SOBEL" : "KẾT QUẢ";
        setMetrics(payload.metrics);
        $("#sobel").disabled = $("#download").disabled = false;
        setStatus("Ảnh đã được xử lý thành công");
      })
      .catch((error) => {
        if (requestId !== sequence) return;
        $("#error").textContent = error.message;
        $("#error").hidden = false;
        $("#result-state").textContent = "CÓ LỖI";
        setStatus("Không thể xử lý ảnh", "error");
      });
  }

  function schedule() {
    // Chờ người dùng dừng kéo thanh trượt một chút rồi mới gửi yêu cầu xử lý.
    window.clearTimeout(timer);
    timer = window.setTimeout(requestProcess, 120);
  }

  function selectFile(nextFile) {
    if (!nextFile) return;
    file = nextFile;
    sequence += 1;
    current = null;
    edgesVisible = false;
    $("#result-title").textContent = "KẾT QUẢ";
    $("#result-state").textContent = "SẴN SÀNG";
    $("#result-dimensions").textContent = "— × —";
    $("#result-badge").textContent = "KẾT QUẢ";
    $("#sobel").classList.remove("active");
    $("#sobel").disabled = $("#download").disabled = true;
    $("#file-name").textContent = file.name;
    $("#file-row").hidden = false;
    dropzone.hidden = true;
    $("#reset").disabled = false;
    filters.forEach((filter) => { filter.checked = filter.value === "none"; });
    document.querySelectorAll(".filter-option").forEach((option) => {
      option.classList.toggle("selected", option.querySelector("input").checked);
      option.classList.remove("disabled");
    });
    updateAvailability();
    $("#error").hidden = true;
    const previewUrl = URL.createObjectURL(file);
    const preview = new Image();
    preview.onload = () => {
      $("#dimensions").textContent = `${preview.naturalWidth} × ${preview.naturalHeight} px`;
      URL.revokeObjectURL(previewUrl);
    };
    preview.onerror = () => URL.revokeObjectURL(previewUrl);
    preview.src = previewUrl;
    $("#file-name").textContent = files.length > 1 ? `${files.length} ảnh · ${file.name}` : file.name;
    renderThumbnails();
    requestProcess();
  }

  function renderThumbnails() {
    const strip = $("#thumbnail-strip");
    if (!strip) return;
    strip.replaceChildren();
    files.forEach((item, index) => {
      const card = document.createElement("div");
      card.className = "thumbnail-item";
      const selectButton = document.createElement("button");
      selectButton.type = "button";
      selectButton.className = "thumbnail";
      selectButton.classList.toggle("active", item === file);
      selectButton.setAttribute("aria-label", `Chọn ảnh ${item.name}`);
      const image = document.createElement("img");
      let url = objectUrls.get(item);
      if (!url) {
        url = URL.createObjectURL(item);
        objectUrls.set(item, url);
      }
      image.src = url;
      image.alt = item.name;
      const caption = document.createElement("span");
      caption.textContent = `${index + 1}. ${item.name}`;
      selectButton.append(image, caption);
      selectButton.addEventListener("click", () => {
        document.querySelectorAll(".thumbnail").forEach((thumbnail) => thumbnail.classList.remove("active"));
        selectButton.classList.add("active");
        selectFile(item);
      });
      const deleteButton = document.createElement("button");
      deleteButton.type = "button";
      deleteButton.className = "thumbnail-delete";
      deleteButton.setAttribute("aria-label", `Xóa ảnh ${item.name}`);
      deleteButton.title = `Xóa ${item.name}`;
      deleteButton.addEventListener("click", () => removeImage(item));
      card.append(selectButton, deleteButton);
      strip.appendChild(card);
    });
    $("#thumbnail-count").textContent = `${files.length} ảnh`;
    $("#thumbnail-panel").hidden = files.length === 0;
  }

  function removeImage(item) {
    const removedIndex = files.indexOf(item);
    if (removedIndex < 0) return;
    files.splice(removedIndex, 1);
    const objectUrl = objectUrls.get(item);
    if (objectUrl) {
      URL.revokeObjectURL(objectUrl);
      objectUrls.delete(item);
    }

    if (item === file) {
      if (files.length) {
        const nextFile = files[Math.min(removedIndex, files.length - 1)];
        renderThumbnails();
        selectFile(nextFile);
      } else {
        clearAllImages();
      }
      return;
    }
    renderThumbnails();
    $("#file-name").textContent = files.length > 1 ? `${files.length} ảnh · ${file.name}` : file.name;
  }

  function loadFiles(nextFiles) {
    const incoming = [...nextFiles];
    if (!incoming.length) return;
    const invalidType = incoming.find((item) => !["image/png", "image/jpeg", "image/webp", "image/bmp"].includes(item.type));
    if (invalidType) {
      $("#error").textContent = "Chỉ hỗ trợ ảnh PNG, JPG, WEBP hoặc BMP.";
      $("#error").hidden = false;
      return;
    }
    const invalidSize = incoming.find((item) => item.size > 16 * 1024 * 1024);
    if (invalidSize) {
      $("#error").textContent = "Dung lượng ảnh tối đa là 16 MB.";
      $("#error").hidden = false;
      return;
    }
    incoming.forEach((item) => {
      if (!files.some((existing) => existing.name === item.name && existing.size === item.size && existing.lastModified === item.lastModified)) {
        files.push(item);
      }
    });
    renderThumbnails();
    selectFile(incoming[0]);
  }

  function resetSettings() {
    // Khôi phục các lựa chọn ban đầu rồi xử lý lại ảnh nếu đang có ảnh tải lên.
    edgesVisible = false;
    $("#result-stage").closest(".image-card").classList.remove("edge-view");
    $("#sobel").classList.remove("active");
    $("#result-title").textContent = "KẾT QUẢ";
    $("#result-badge").textContent = "KẾT QUẢ";
    $("#gamma-enabled").checked = false;
    $("#contrast-enabled").checked = false;
    $("#gamma").value = "0.7";
    $("#contrast").value = "1.3";
    $("#gamma-value").textContent = "0.70";
    $("#contrast-value").textContent = "1.30×";
    $("#kernel").value = "3";
    $("#noise-enabled").checked = false;
    $("#noise-type").value = "gaussian";
    $("#noise-sigma").value = "20";
    $("#noise-sigma-value").textContent = "20";
    $("#salt-pepper-probability").value = "0.05";
    $("#salt-pepper-value").textContent = "0.05";
    syncNoiseControls();
    filters.forEach((filter) => { filter.checked = filter.value === "none"; });
    document.querySelectorAll(".filter-option").forEach((option) => option.classList.toggle("selected", option.querySelector("input").checked));
    updateAvailability();
    if (file) schedule();
  }

  function syncNoiseControls() {
    const noiseType = $("#noise-type");
    if (!noiseType) return;
    const isSaltPepper = noiseType.value === "salt-pepper";
    $("#noise-sigma-row").hidden = isSaltPepper;
    $("#noise-sigma").hidden = isSaltPepper;
    $("#salt-pepper-row").hidden = !isSaltPepper;
    $("#salt-pepper-probability").hidden = !isSaltPepper;
    updateAvailability();
  }

  input.addEventListener("change", (event) => loadFiles(event.target.files));
  // Cho phép kéo-thả ảnh vào vùng tải lên giống như chọn tệp từ thiết bị.
  dropzone.addEventListener("dragover", (event) => { event.preventDefault(); dropzone.classList.add("dragover"); });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragover");
    loadFiles(event.dataTransfer.files);
  });
  $("#gamma-enabled").addEventListener("change", () => { updateAvailability(); schedule(); });
  $("#contrast-enabled").addEventListener("change", () => { updateAvailability(); schedule(); });
  $("#gamma").addEventListener("input", (event) => { $("#gamma-value").textContent = Number(event.target.value).toFixed(2); schedule(); });
  $("#contrast").addEventListener("input", (event) => { $("#contrast-value").textContent = `${Number(event.target.value).toFixed(2)}×`; schedule(); });
  filters.forEach((filter) => filter.addEventListener("change", () => {
    const noneFilter = filters.find((item) => item.value === "none");
    if (filter.value === "none" && filter.checked) {
      filters.filter((item) => item !== filter).forEach((item) => { item.checked = false; });
    } else if (filter.value !== "none" && filter.checked) {
      if (noneFilter) noneFilter.checked = false;
    }
    if (!getSelectedFilters().length && noneFilter) {
      noneFilter.checked = true;
    }
    document.querySelectorAll(".filter-option").forEach((option) => option.classList.toggle("selected", option.querySelector("input").checked));
    updateAvailability();
    schedule();
  }));
  $("#kernel").addEventListener("change", schedule);
  if ($("#noise-enabled")) {
    $("#noise-enabled").addEventListener("change", () => { syncNoiseControls(); schedule(); });
  }
  if ($("#noise-type")) {
    $("#noise-type").addEventListener("change", () => { syncNoiseControls(); schedule(); });
  }
  if ($("#noise-sigma")) {
    $("#noise-sigma").addEventListener("input", (event) => {
      $("#noise-sigma-value").textContent = event.target.value;
      schedule();
    });
  }
  if ($("#salt-pepper-probability")) {
    $("#salt-pepper-probability").addEventListener("input", (event) => {
      $("#salt-pepper-value").textContent = Number(event.target.value).toFixed(2);
      schedule();
    });
  }
  $("#reset").addEventListener("click", resetSettings);
  function clearAllImages() {
    sequence += 1;
    file = current = null;
    files = [];
    objectUrls.forEach((url) => URL.revokeObjectURL(url));
    objectUrls.clear();
    $("#thumbnail-strip").replaceChildren();
    $("#thumbnail-panel").hidden = true;
    input.value = "";
    originalImage.hidden = resultImage.hidden = true;
    originalImage.removeAttribute("src");
    resultImage.removeAttribute("src");
    $("#original-stage .placeholder").hidden = $("#result-stage .placeholder").hidden = false;
    $("#original-stage .stage-hint").hidden = $("#result-stage .stage-hint").hidden = false;
    $("#file-row").hidden = false;
    dropzone.hidden = false;
    $("#file-row").hidden = true;
    $("#original-caption").textContent = "Chưa có ảnh tải lên";
    $("#result-caption").textContent = "Chờ ảnh đầu vào";
    $("#dimensions").textContent = "— × —";
    $("#result-dimensions").textContent = "— × —";
    $("#psnr").innerHTML = "— <small>dB</small>";
    $("#ssim").textContent = $("#mse").textContent = $("#mae").textContent =
      $("#sobel-ssim").textContent = $("#edge-fom").textContent = "—";
    $("#sobel").disabled = $("#download").disabled = true;
    $("#reset").disabled = true;
    $("#error").hidden = true;
    resetSettings();
    setStatus("Đang chờ ảnh của bạn");
  }
  $("#remove").addEventListener("click", clearAllImages);
  $("#remove-all-images").addEventListener("click", clearAllImages);
  $("#sobel").addEventListener("click", () => {
    // Đổi ảnh kết quả giữa ảnh đã xử lý và bản đồ đường biên Sobel.
    if (!current) return;
    edgesVisible = !edgesVisible;
    $("#result-image").src = edgesVisible ? current.edges : current.result;
    $("#result-stage").closest(".image-card").classList.toggle("edge-view", edgesVisible);
    $("#sobel").classList.toggle("active", edgesVisible);
    $("#result-title").textContent = edgesVisible ? "ĐƯỜNG BIÊN SOBEL" : "KẾT QUẢ";
    $("#result-badge").textContent = edgesVisible ? "SOBEL" : "KẾT QUẢ";
    $("#result-caption").textContent = edgesVisible ? "Bản đồ biên Sobel" : `Đã xử lý · ${file.name}`;
  });
  $("#download").addEventListener("click", () => {
    // Tải xuống đúng phiên bản đang hiển thị: ảnh xử lý hoặc ảnh Sobel.
    if (!current || !file) return;
    const link = document.createElement("a");
    link.href = edgesVisible ? current.edges : current.result;
    link.download = `${file.name.replace(/\.[^.]+$/, "")}_${edgesVisible ? "sobel" : "enhanced"}.png`;
    link.click();
  });

  syncNoiseControls();
  updateAvailability();
})();
