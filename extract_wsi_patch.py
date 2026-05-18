#!/usr/bin/env python3
"""Extract one PNG patch from a Philips iSyntax/i2Syntax WSI."""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image


VALID_EXTENSIONS = {".isyntax", ".i2syntax"}
DEFAULT_BACKGROUND = (255, 255, 255)


class ExtractionError(RuntimeError):
    """Raised for expected user-facing extraction failures."""


@dataclass(frozen=True)
class LevelInfo:
    width: int
    height: int
    downsample_x: int
    downsample_y: int


def parse_background(value: str) -> tuple[int, int, int]:
    parts = value.split(",")
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("background must be formatted as R,G,B")

    try:
        rgb = tuple(int(part.strip()) for part in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("background values must be integers") from exc

    if any(channel < 0 or channel > 255 for channel in rgb):
        raise argparse.ArgumentTypeError("background values must be between 0 and 255")

    return rgb  # type: ignore[return-value]


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("value must be an integer") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be greater than 0")
    return parsed


def non_negative_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("value must be an integer") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be greater than or equal to 0")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract a square RGB PNG patch from a Philips .isyntax/.i2syntax WSI."
    )
    parser.add_argument("--input", required=True, help="Path to a .isyntax or .i2syntax WSI file.")
    parser.add_argument("--output-dir", required=True, help="Directory where the PNG patch is saved.")
    parser.add_argument("--x", required=True, type=int, help="Level 0 x coordinate of the patch top-left.")
    parser.add_argument("--y", required=True, type=int, help="Level 0 y coordinate of the patch top-left.")
    parser.add_argument("--patch-size", default=4096, type=positive_int, help="Output patch width/height in pixels.")
    parser.add_argument("--level", default=0, type=non_negative_int, help="Pyramid level to extract. Coordinates stay level 0 based.")
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Allow requests crossing slide boundaries and fill missing pixels with the background color.",
    )
    parser.add_argument(
        "--background",
        default=DEFAULT_BACKGROUND,
        type=parse_background,
        help="RGB background for partial patches, formatted as R,G,B. Default: 255,255,255.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite the output file if it already exists.")
    parser.add_argument("--log-file", help="Optional log file for success/failure details.")
    return parser


def configure_logging(log_file: str | None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path, encoding="utf-8"))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )


def import_pixel_engine():
    try:
        from philips_pixel_engine import (  # type: ignore[import-not-found]
            BufferType,
            PixelEngine,
            SoftwareRenderBackend,
            SoftwareRenderContext,
        )
    except Exception as exc:
        raise ExtractionError(
            "Philips PixelEngine Python binding import failed. "
            "Install Philips PathologySDK and the philips_pixel_engine binding, then retry. "
            "See ENVIRONMENT_SETUP.md for setup and verification steps. "
            f"Original error: {exc}"
        ) from exc

    return PixelEngine, SoftwareRenderBackend, SoftwareRenderContext, BufferType


def open_view(input_path: Path):
    PixelEngine, SoftwareRenderBackend, SoftwareRenderContext, BufferType = import_pixel_engine()

    try:
        backend = SoftwareRenderBackend()
        context = SoftwareRenderContext()
        engine = PixelEngine(backend, context)
        facade = engine["in"]
        facade.open(str(input_path))

        wsi = facade["WSI"]
        source_view = wsi.sourceView()
        source_view.truncation(False, False, {0: [0, 0, 0]})

        if source_view.bitsStored() == 9:
            view = source_view.addChainedView()
            view.addFilter("Linear16ToSRGB8")
        else:
            view = source_view
    except Exception as exc:
        raise ExtractionError(f"Failed to open WSI with Philips PixelEngine: {exc}") from exc

    return view, BufferType


def collect_levels(view) -> list[LevelInfo]:
    levels: list[LevelInfo] = []
    try:
        level_count = int(view.numDerivedLevels())
        for level in range(level_count):
            ranges = view.dimensionRanges(level)
            start_x, step_x, end_x = ranges[0]
            start_y, step_y, end_y = ranges[1]
            width = int((end_x - start_x) / step_x) + 1
            height = int((end_y - start_y) / step_y) + 1
            levels.append(
                LevelInfo(
                    width=width,
                    height=height,
                    downsample_x=int(step_x),
                    downsample_y=int(step_y),
                )
            )
    except Exception as exc:
        raise ExtractionError(f"Failed to read WSI pyramid metadata: {exc}") from exc

    if not levels:
        raise ExtractionError("WSI has no readable pyramid levels.")
    return levels


def validate_request(
    *,
    x: int,
    y: int,
    patch_size: int,
    level: int,
    allow_partial: bool,
    levels: Sequence[LevelInfo],
) -> LevelInfo:
    if level >= len(levels):
        raise ExtractionError(f"Requested level {level}, but WSI has levels 0..{len(levels) - 1}.")

    level0 = levels[0]
    target = levels[level]
    end_x = x + target.downsample_x * (patch_size - 1)
    end_y = y + target.downsample_y * (patch_size - 1)

    crosses_boundary = x < 0 or y < 0 or end_x >= level0.width or end_y >= level0.height
    if crosses_boundary and not allow_partial:
        raise ExtractionError(
            "Requested patch crosses slide boundary. "
            f"level0_size=({level0.width}, {level0.height}), "
            f"request=({x}, {y})..({end_x}, {end_y}), level={level}, patch_size={patch_size}. "
            "Use --allow-partial to pad boundary areas."
        )

    return target


def read_patch(
    *,
    view,
    buffer_type,
    x: int,
    y: int,
    patch_size: int,
    level: int,
    level_info: LevelInfo,
    background: tuple[int, int, int],
) -> Image.Image:
    if level_info.downsample_x != level_info.downsample_y:
        raise ExtractionError(
            f"Non-square downsample is not supported: ({level_info.downsample_x}, {level_info.downsample_y})."
        )

    downsample = level_info.downsample_x
    aligned_x = int(x - x % downsample)
    aligned_y = int(y - y % downsample)
    end_x = int(aligned_x + downsample * (patch_size - 1))
    end_y = int(aligned_y + downsample * (patch_size - 1))
    roi_coords = [[aligned_x, end_x, aligned_y, end_y, level]]

    try:
        regions = view.requestRegions(
            roi_coords,
            view.dataEnvelopes(level),
            False,
            list(background),
            buffer_type.RGB,
        )
        region_x0, region_x1, region_y0, region_y1, _ = regions[0].range()
        width = int((region_x1 - region_x0) / downsample) + 1
        height = int((region_y1 - region_y0) / downsample) + 1
        pixels = np.empty(width * height * 3, dtype=np.uint8)
        regions[0].get(pixels)
    except Exception as exc:
        raise ExtractionError(f"Failed to read pixel data from requested region: {exc}") from exc

    image = Image.frombuffer("RGB", (width, height), pixels, "raw", "RGB", 0, 1)
    if image.size != (patch_size, patch_size):
        canvas = Image.new("RGB", (patch_size, patch_size), background)
        offset_x = max(0, int((region_x0 - aligned_x) / downsample))
        offset_y = max(0, int((region_y0 - aligned_y) / downsample))
        paste_width = max(0, min(image.width, patch_size - offset_x))
        paste_height = max(0, min(image.height, patch_size - offset_y))
        if paste_width > 0 and paste_height > 0:
            canvas.paste(image.crop((0, 0, paste_width, paste_height)), (offset_x, offset_y))
        image = canvas
    return image.convert("RGB")


def output_path_for(input_path: Path, output_dir: Path, x: int, y: int) -> Path:
    return output_dir / f"{input_path.stem}_{x}_{y}.png"


def validate_input_path(input_path: Path) -> None:
    if input_path.suffix.lower() not in VALID_EXTENSIONS:
        allowed = ", ".join(sorted(VALID_EXTENSIONS))
        raise ExtractionError(f"Unsupported input extension '{input_path.suffix}'. Allowed extensions: {allowed}.")
    if not input_path.is_file():
        raise ExtractionError(f"Input WSI file does not exist or is not a file: {input_path}")


def run(args: argparse.Namespace) -> Path:
    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()

    validate_input_path(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_path_for(input_path, output_dir, args.x, args.y)
    if output_path.exists() and not args.overwrite:
        raise ExtractionError(f"Output file already exists: {output_path}. Use --overwrite to replace it.")

    logging.info("Opening WSI: %s", input_path)
    view, buffer_type = open_view(input_path)
    levels = collect_levels(view)
    logging.info("WSI level 0 size: %sx%s; levels: %s", levels[0].width, levels[0].height, len(levels))

    level_info = validate_request(
        x=args.x,
        y=args.y,
        patch_size=args.patch_size,
        level=args.level,
        allow_partial=args.allow_partial,
        levels=levels,
    )

    logging.info(
        "Extracting patch: x=%s y=%s level=%s patch_size=%s downsample=(%s,%s)",
        args.x,
        args.y,
        args.level,
        args.patch_size,
        level_info.downsample_x,
        level_info.downsample_y,
    )
    image = read_patch(
        view=view,
        buffer_type=buffer_type,
        x=args.x,
        y=args.y,
        patch_size=args.patch_size,
        level=args.level,
        level_info=level_info,
        background=args.background,
    )
    image.save(output_path, format="PNG")
    logging.info("Saved RGB PNG patch: %s size=%s mode=%s", output_path, image.size, image.mode)
    return output_path


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_file)

    try:
        run(args)
    except ExtractionError as exc:
        logging.error("Extraction failed: %s", exc)
        return 1
    except KeyboardInterrupt:
        logging.error("Extraction interrupted by user.")
        return 130

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
