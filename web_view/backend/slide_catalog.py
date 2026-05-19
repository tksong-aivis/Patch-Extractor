from __future__ import annotations

from pathlib import Path

from extract_wsi_patch import VALID_EXTENSIONS, ExtractionError, validate_input_path


def list_slides(wsi_dir: Path) -> list[dict[str, str | int]]:
    root = wsi_dir.expanduser().resolve()
    if not root.is_dir():
        raise ExtractionError(f"WSI directory does not exist: {root}")

    slides: list[dict[str, str | int]] = []
    for path in sorted(root.iterdir()):
        if path.is_file() and path.suffix.lower() in VALID_EXTENSIONS:
            slides.append(
                {
                    "id": path.name,
                    "name": path.name,
                    "size_bytes": path.stat().st_size,
                }
            )
    return slides


def resolve_slide_path(wsi_dir: Path, slide_id: str) -> Path:
    if not slide_id or slide_id != Path(slide_id).name:
        raise ExtractionError("Invalid slide id.")

    root = wsi_dir.expanduser().resolve()
    path = (root / slide_id).resolve()
    if path.parent != root:
        raise ExtractionError("Invalid slide path.")

    validate_input_path(path)
    return path
