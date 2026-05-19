from __future__ import annotations

from io import BytesIO
from math import ceil

from PIL import Image

from .wsi_service import WSIService


class TileService:
    def __init__(self, wsi: WSIService) -> None:
        self.wsi = wsi

    def tile_png(self, *, dzi_level: int, tile_x: int, tile_y: int) -> bytes:
        metadata = self.wsi.metadata()
        if dzi_level < 0 or dzi_level > metadata.dzi_max_level:
            raise ValueError(f"DZI level must be between 0 and {metadata.dzi_max_level}.")
        if tile_x < 0 or tile_y < 0:
            raise ValueError("Tile coordinates must be greater than or equal to 0.")

        requested_downsample = 2 ** (metadata.dzi_max_level - dzi_level)
        level_width = ceil(metadata.width / requested_downsample)
        level_height = ceil(metadata.height / requested_downsample)
        tile_left = tile_x * metadata.tile_size
        tile_top = tile_y * metadata.tile_size
        output_width = min(metadata.tile_size, level_width - tile_left)
        output_height = min(metadata.tile_size, level_height - tile_top)
        if output_width <= 0 or output_height <= 0:
            raise ValueError("Tile coordinate is outside the slide.")

        source_level, source_info = self.wsi.choose_source_level(requested_downsample)
        source_downsample = source_info.downsample_x
        source_width = max(1, ceil(output_width * requested_downsample / source_downsample))
        source_height = max(1, ceil(output_height * requested_downsample / source_downsample))
        level0_x = tile_left * requested_downsample
        level0_y = tile_top * requested_downsample

        image = self.wsi.read_region(
            x=level0_x,
            y=level0_y,
            width=source_width,
            height=source_height,
            level=source_level,
        )
        if image.size != (output_width, output_height):
            image = image.resize((output_width, output_height), Image.Resampling.BILINEAR)

        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

