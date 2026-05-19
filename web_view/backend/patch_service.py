from __future__ import annotations

from io import BytesIO

from extract_wsi_patch import DEFAULT_BACKGROUND, ExtractionError, read_patch, validate_request

from .wsi_service import WSIService


class PatchService:
    def __init__(self, wsi: WSIService) -> None:
        self.wsi = wsi

    def patch_png(
        self,
        *,
        x: int,
        y: int,
        allow_partial: bool,
        background: tuple[int, int, int] = DEFAULT_BACKGROUND,
    ) -> bytes:
        if x < 0 or y < 0:
            raise ExtractionError("Patch coordinates must be greater than or equal to 0.")

        level_info = validate_request(
            x=x,
            y=y,
            patch_size=self.wsi.patch_size,
            level=0,
            allow_partial=allow_partial,
            levels=self.wsi.levels,
        )
        image = read_patch(
            view=self.wsi.view,
            buffer_type=self.wsi.buffer_type,
            x=x,
            y=y,
            patch_size=self.wsi.patch_size,
            level=0,
            level_info=level_info,
            background=background,
        )
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

