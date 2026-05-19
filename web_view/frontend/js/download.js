export function downloadPatch(x, y, api) {
  const anchor = document.createElement("a");
  anchor.href = api.patchDownloadUrl(x, y);
  anchor.download = "";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
}
