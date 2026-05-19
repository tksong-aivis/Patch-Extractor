from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from math import ceil, log2
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from extract_wsi_patch import (  # noqa: E402
    DEFAULT_BACKGROUND,
    ExtractionError,
    LevelInfo,
    collect_levels,
    open_view,
    validate_input_path,
)


@dataclass(frozen=True)
class SlideMetadata:
    path: str
    name: str
    width: int
    height: int
    tile_size: int
    patch_size: int
    dzi_max_level: int
    levels: list[dict[str, int]]


class WSIService:
    def __init__(self, input_path: Path, tile_size: int, patch_size: int) -> None:
        self.input_path = input_path.expanduser().resolve()
        self.tile_size = tile_size
        self.patch_size = patch_size
        self._view = None
        self._buffer_type = None
        self._levels: list[LevelInfo] | None = None

    @property
    def view(self):
        self._ensure_open()
        return self._view

    @property
    def buffer_type(self):
        self._ensure_open()
        return self._buffer_type

    @property
    def levels(self) -> list[LevelInfo]:
        self._ensure_open()
        assert self._levels is not None
        return self._levels

    def metadata(self) -> SlideMetadata:
        level0 = self.levels[0]
        return SlideMetadata(
            path=str(self.input_path),
            name=self.input_path.name,
            width=level0.width,
            height=level0.height,
            tile_size=self.tile_size,
            patch_size=self.patch_size,
            dzi_max_level=ceil(log2(max(level0.width, level0.height))),
            levels=[asdict(level) for level in self.levels],
        )

    def choose_source_level(self, requested_downsample: int) -> tuple[int, LevelInfo]:
        candidates = [
            (index, level)
            for index, level in enumerate(self.levels)
            if level.downsample_x == level.downsample_y and level.downsample_x <= requested_downsample
        ]
        if not candidates:
            return 0, self.levels[0]
        return max(candidates, key=lambda item: item[1].downsample_x)

    def read_region(
        self,
        *,
        x: int,
        y: int,
        width: int,
        height: int,
        level: int,
        background: tuple[int, int, int] = DEFAULT_BACKGROUND,
    ) -> Image.Image:
        if level < 0 or level >= len(self.levels):
            raise ExtractionError(f"Requested level {level}, but WSI has levels 0..{len(self.levels) - 1}.")

        level_info = self.levels[level]
        if level_info.downsample_x != level_info.downsample_y:
            raise ExtractionError(
                f"Non-square downsample is not supported: ({level_info.downsample_x}, {level_info.downsample_y})."
            )

        downsample = level_info.downsample_x
        aligned_x = int(x - x % downsample)
        aligned_y = int(y - y % downsample)
        end_x = int(aligned_x + downsample * (width - 1))
        end_y = int(aligned_y + downsample * (height - 1))
        roi_coords = [[aligned_x, end_x, aligned_y, end_y, level]]

        try:
            regions = self.view.requestRegions(
                roi_coords,
                self.view.dataEnvelopes(level),
                False,
                list(background),
                self.buffer_type.RGB,
            )
            region_x0, region_x1, region_y0, region_y1, _ = regions[0].range()
            region_width = int((region_x1 - region_x0) / downsample) + 1
            region_height = int((region_y1 - region_y0) / downsample) + 1
            pixels = np.empty(region_width * region_height * 3, dtype=np.uint8)
            regions[0].get(pixels)
        except Exception as exc:
            raise ExtractionError(f"Failed to read pixel data from requested region: {exc}") from exc

        image = Image.frombuffer("RGB", (region_width, region_height), pixels, "raw", "RGB", 0, 1)
        if image.size == (width, height):
            return image.convert("RGB")

        canvas = Image.new("RGB", (width, height), background)
        offset_x = max(0, int((region_x0 - aligned_x) / downsample))
        offset_y = max(0, int((region_y0 - aligned_y) / downsample))
        paste_width = max(0, min(image.width, width - offset_x))
        paste_height = max(0, min(image.height, height - offset_y))
        if paste_width > 0 and paste_height > 0:
            canvas.paste(image.crop((0, 0, paste_width, paste_height)), (offset_x, offset_y))
        return canvas.convert("RGB")

    def _ensure_open(self) -> None:
        if self._view is not None:
            return
        validate_input_path(self.input_path)
        self._view, self._buffer_type = open_view(self.input_path)
        self._levels = collect_levels(self._view)


@lru_cache(maxsize=8)
def get_wsi_service(input_path: str, tile_size: int, patch_size: int) -> WSIService:
    return WSIService(Path(input_path), tile_size=tile_size, patch_size=patch_size)

