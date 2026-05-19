function formatBytes(sizeBytes) {
  if (sizeBytes < 1024) {
    return `${sizeBytes} B`;
  }
  if (sizeBytes < 1024 * 1024) {
    return `${(sizeBytes / 1024).toFixed(1)} KB`;
  }
  if (sizeBytes < 1024 * 1024 * 1024) {
    return `${(sizeBytes / (1024 * 1024)).toFixed(1)} MB`;
  }
  return `${(sizeBytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

function viewerUrl(slideId) {
  return `/viewer?slide=${encodeURIComponent(slideId)}`;
}

async function loadSlides() {
  const statusElement = document.getElementById("browse-status");
  const listElement = document.getElementById("slide-list");

  try {
    const response = await fetch("/api/slides");
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: response.statusText }));
      throw new Error(error.detail || "Failed to load slide list.");
    }

    const { slides } = await response.json();
    if (!slides.length) {
      statusElement.textContent = "WSI 폴더에 표시할 .isyntax / .i2syntax 파일이 없습니다.";
      return;
    }

    statusElement.hidden = true;
    listElement.hidden = false;

    for (const slide of slides) {
      const item = document.createElement("li");
      item.className = "slide-item";

      const link = document.createElement("a");
      link.className = "slide-link";
      link.href = viewerUrl(slide.id);

      const name = document.createElement("span");
      name.className = "slide-name";
      name.textContent = slide.name;

      const meta = document.createElement("span");
      meta.className = "slide-meta";
      meta.textContent = formatBytes(slide.size_bytes);

      link.append(name, meta);
      item.append(link);
      listElement.append(item);
    }
  } catch (error) {
    statusElement.textContent = error.message || String(error);
    statusElement.classList.add("error");
  }
}

loadSlides();
