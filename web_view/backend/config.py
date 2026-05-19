from __future__ import annotations

import os
from pathlib import Path


WEB_VIEW_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = WEB_VIEW_DIR.parent

WSI_DIR = Path(os.environ.get("WSI_DIR", PROJECT_ROOT / "WSI")).expanduser().resolve()

PATCH_SIZE = int(os.environ.get("PATCH_SIZE", "4096"))
TILE_SIZE = int(os.environ.get("TILE_SIZE", "512"))
ALLOW_PARTIAL_PATCH = os.environ.get("ALLOW_PARTIAL_PATCH", "true").lower() == "true"
BACKGROUND = tuple(int(part) for part in os.environ.get("BACKGROUND", "255,255,255").split(","))
