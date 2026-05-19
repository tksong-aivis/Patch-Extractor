function slideQuery(slideId) {
  return `slide=${encodeURIComponent(slideId)}`;
}

export function createSlideApi(slideId) {
  const query = slideQuery(slideId);

  return {
    slideId,
    async fetchMetadata() {
      const response = await fetch(`/api/slide/metadata?${query}`);
      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(error.detail || "Failed to load slide metadata.");
      }
      return response.json();
    },
    tileUrl(level, x, y) {
      return `/api/slide/tile/${level}/${x}/${y}?${query}`;
    },
    patchDownloadUrl(x, y) {
      return `/api/patch/download?x=${encodeURIComponent(x)}&y=${encodeURIComponent(y)}&${query}`;
    },
  };
}
