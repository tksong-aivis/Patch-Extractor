export class PatchOverlay {
  constructor({ viewer, metadata, overlayElement, cursorCoordElement, coordElement, zoomElement }) {
    this.viewer = viewer;
    this.metadata = metadata;
    this.overlayElement = overlayElement;
    this.cursorCoordElement = cursorCoordElement;
    this.coordElement = coordElement;
    this.zoomElement = zoomElement;
  }

  pixelToImagePoint(pixel) {
    const imagePoint = this.viewer.viewport.viewerElementToImageCoordinates(pixel);
    const x = Math.floor(imagePoint.x);
    const y = Math.floor(imagePoint.y);
    if (!this.isInsideSlide(x, y)) {
      return null;
    }
    return { x, y };
  }

  updateCursor(clientX, clientY, pixel) {
    const point = this.pixelToImagePoint(pixel);
    if (!point) {
      this.hideCursorCoord();
      return null;
    }

    this.showCursorCoord(clientX, clientY, point.x, point.y);
    this.zoomElement.textContent = `zoom: ${this.viewer.viewport.getZoom(true).toFixed(2)}x`;
    return point;
  }

  showCursorCoord(clientX, clientY, x, y) {
    this.cursorCoordElement.hidden = false;
    this.cursorCoordElement.style.left = `${clientX + 14}px`;
    this.cursorCoordElement.style.top = `${clientY + 14}px`;
    this.cursorCoordElement.textContent = `x: ${x.toLocaleString()}, y: ${y.toLocaleString()}`;
  }

  hideCursorCoord() {
    this.cursorCoordElement.hidden = true;
  }

  setStatusCoord(x, y) {
    this.coordElement.textContent = `x: ${x.toLocaleString()}, y: ${y.toLocaleString()}`;
  }

  clearStatusCoord() {
    this.coordElement.textContent = "x: -, y: -";
  }

  draw(x, y) {
    const topLeft = this.viewer.viewport.imageToViewerElementCoordinates(new OpenSeadragon.Point(x, y));
    const bottomRight = this.viewer.viewport.imageToViewerElementCoordinates(
      new OpenSeadragon.Point(x + this.metadata.patch_size, y + this.metadata.patch_size)
    );

    this.overlayElement.hidden = false;
    this.overlayElement.style.left = `${topLeft.x}px`;
    this.overlayElement.style.top = `${topLeft.y}px`;
    this.overlayElement.style.width = `${Math.max(1, bottomRight.x - topLeft.x)}px`;
    this.overlayElement.style.height = `${Math.max(1, bottomRight.y - topLeft.y)}px`;
  }

  hide() {
    this.overlayElement.hidden = true;
  }

  isInsideSlide(x, y) {
    return x >= 0 && y >= 0 && x < this.metadata.width && y < this.metadata.height;
  }
}
