import { createSlideApi } from "./api.js";
import { downloadPatch } from "./download.js";
import { PatchOverlay } from "./overlay.js";

const slideId = new URLSearchParams(window.location.search).get("slide");
if (!slideId) {
  window.location.replace("/");
}

const viewerElement = document.getElementById("openseadragon-viewer");
const overlayElement = document.getElementById("patch-overlay");
const cursorCoordElement = document.getElementById("cursor-coord");
const coordElement = document.getElementById("coord-display");
const zoomElement = document.getElementById("zoom-display");
const downloadButton = document.getElementById("download-button");
const slideNameElement = document.getElementById("slide-name");
const messageElement = document.getElementById("message");

const DRAG_THRESHOLD_PX = 6;

let hoverPoint = null;
let lockedPoint = null;
let patchLocked = false;

let pointerActive = false;
let pointerDragged = false;
let pointerStart = null;

function showMessage(text, isError = false) {
  messageElement.textContent = text;
  messageElement.classList.toggle("error", isError);
  messageElement.hidden = false;
  window.clearTimeout(showMessage.timer);
  showMessage.timer = window.setTimeout(() => {
    messageElement.hidden = true;
  }, 3600);
}

function buildTileSource(metadata, api) {
  return {
    width: metadata.width,
    height: metadata.height,
    tileSize: metadata.tile_size,
    minLevel: 0,
    maxLevel: metadata.dzi_max_level,
    getTileUrl(level, x, y) {
      return api.tileUrl(level, x, y);
    },
  };
}

function eventToViewerPoint(event) {
  const rect = viewerElement.getBoundingClientRect();
  return new OpenSeadragon.Point(event.clientX - rect.left, event.clientY - rect.top);
}

function activePatchPoint() {
  return patchLocked ? lockedPoint : hoverPoint;
}

function resetPointerGesture() {
  pointerActive = false;
  pointerDragged = false;
  pointerStart = null;
}

function markPointerDrag(clientX, clientY) {
  if (!pointerActive || !pointerStart || pointerDragged) {
    return;
  }
  const dx = clientX - pointerStart.x;
  const dy = clientY - pointerStart.y;
  if (dx * dx + dy * dy > DRAG_THRESHOLD_PX * DRAG_THRESHOLD_PX) {
    pointerDragged = true;
  }
}

async function start() {
  if (!slideId) {
    return;
  }

  const api = createSlideApi(slideId);

  try {
    const metadata = await api.fetchMetadata();
    slideNameElement.textContent = `${metadata.name} · ${metadata.width.toLocaleString()} x ${metadata.height.toLocaleString()}`;

    const viewer = OpenSeadragon({
      element: viewerElement,
      prefixUrl: "https://cdn.jsdelivr.net/npm/openseadragon@4.1.1/build/openseadragon/images/",
      tileSources: buildTileSource(metadata, api),
      showNavigator: true,
      navigatorPosition: "BOTTOM_RIGHT",
      animationTime: 0.18,
      blendTime: 0.05,
      constrainDuringPan: true,
      visibilityRatio: 0.8,
      minZoomImageRatio: 0.7,
      gestureSettingsMouse: {
        clickToZoom: false,
      },
    });

    const overlay = new PatchOverlay({
      viewer,
      metadata,
      overlayElement,
      cursorCoordElement,
      coordElement,
      zoomElement,
    });

    function lockPatch(point) {
      patchLocked = true;
      lockedPoint = point;
      overlayElement.classList.add("is-locked");
      overlay.setStatusCoord(point.x, point.y);
      overlay.draw(point.x, point.y);
      downloadButton.disabled = false;
      showMessage(`Patch fixed: x=${point.x.toLocaleString()}, y=${point.y.toLocaleString()}`);
    }

    function unlockPatch() {
      if (!patchLocked) {
        return;
      }
      patchLocked = false;
      lockedPoint = null;
      overlayElement.classList.remove("is-locked");
      overlay.clearStatusCoord();
      downloadButton.disabled = true;
      if (hoverPoint) {
        overlay.draw(hoverPoint.x, hoverPoint.y);
      } else {
        overlay.hide();
      }
    }

    viewer.addHandler("open", () => {
      zoomElement.textContent = `zoom: ${viewer.viewport.getZoom(true).toFixed(2)}x`;
    });

    viewerElement.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) {
        return;
      }
      pointerActive = true;
      pointerDragged = false;
      pointerStart = { x: event.clientX, y: event.clientY };
    });

    window.addEventListener("pointermove", (event) => {
      if (pointerActive) {
        markPointerDrag(event.clientX, event.clientY);
      }
    });

    viewerElement.addEventListener("pointermove", (event) => {
      hoverPoint = overlay.updateCursor(event.clientX, event.clientY, eventToViewerPoint(event));
      if (!patchLocked) {
        if (hoverPoint) {
          overlay.draw(hoverPoint.x, hoverPoint.y);
        } else {
          overlay.hide();
        }
      }
    });

    function finishPointerGesture(event) {
      if (event.button !== 0 || !pointerActive) {
        return;
      }

      const wasDrag = pointerDragged;
      resetPointerGesture();

      if (wasDrag) {
        return;
      }

      const point = overlay.pixelToImagePoint(eventToViewerPoint(event));
      if (point) {
        lockPatch(point);
      }
    }

    window.addEventListener("pointerup", finishPointerGesture);
    window.addEventListener("pointercancel", resetPointerGesture);

    viewerElement.addEventListener("pointerleave", () => {
      overlay.hideCursorCoord();
      hoverPoint = null;
      if (!patchLocked) {
        overlay.hide();
        overlay.clearStatusCoord();
      }
    });

    // OpenSeadragon pan gesture can bypass our pointer distance check in edge cases.
    viewer.addHandler("canvas-drag", () => {
      pointerDragged = true;
    });

    viewer.addHandler("animation", () => {
      const point = activePatchPoint();
      if (point) {
        overlay.draw(point.x, point.y);
      }
      zoomElement.textContent = `zoom: ${viewer.viewport.getZoom(true).toFixed(2)}x`;
    });

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || event.defaultPrevented) {
        return;
      }
      if (!patchLocked) {
        return;
      }
      unlockPatch();
      showMessage("Patch selection cleared. (Esc)");
    });

    downloadButton.addEventListener("click", () => {
      if (!lockedPoint) {
        showMessage("Click on the slide to fix a patch region first.", true);
        return;
      }
      downloadPatch(lockedPoint.x, lockedPoint.y, api);
      showMessage(`Downloading patch at x=${lockedPoint.x.toLocaleString()}, y=${lockedPoint.y.toLocaleString()}`);
    });
  } catch (error) {
    slideNameElement.textContent = "Slide load failed";
    showMessage(error.message || String(error), true);
  }
}

start();
