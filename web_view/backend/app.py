from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from extract_wsi_patch import ExtractionError

from . import config
from .patch_service import PatchService
from .slide_catalog import list_slides, resolve_slide_path
from .tile_service import TileService
from .wsi_service import get_wsi_service


app = FastAPI(title="WSI Web Viewer")


def slide_path(slide: str) -> Path:
    try:
        return resolve_slide_path(config.WSI_DIR, slide)
    except ExtractionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def services(slide: str) -> tuple[TileService, PatchService]:
    path = slide_path(slide)
    wsi = get_wsi_service(str(path), config.TILE_SIZE, config.PATCH_SIZE)
    return TileService(wsi), PatchService(wsi)


@app.get("/api/slides")
def slides():
    try:
        return {"slides": list_slides(config.WSI_DIR)}
    except ExtractionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/slide/metadata")
def slide_metadata(slide: str = Query(..., min_length=1)):
    try:
        path = slide_path(slide)
        wsi = get_wsi_service(str(path), config.TILE_SIZE, config.PATCH_SIZE)
        return wsi.metadata()
    except ExtractionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/slide/tile/{level}/{x}/{y}")
def slide_tile(level: int, x: int, y: int, slide: str = Query(..., min_length=1)):
    tile_service, _ = services(slide)
    try:
        png = tile_service.tile_png(dzi_level=level, tile_x=x, tile_y=y)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ExtractionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return Response(content=png, media_type="image/png")


@app.get("/api/patch/download")
def patch_download(
    x: int = Query(..., ge=0),
    y: int = Query(..., ge=0),
    slide: str = Query(..., min_length=1),
):
    path = slide_path(slide)
    _, patch_service = services(slide)
    try:
        png = patch_service.patch_png(
            x=x,
            y=y,
            allow_partial=config.ALLOW_PARTIAL_PATCH,
            background=config.BACKGROUND,
        )
    except ExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    filename = f"{path.stem}_{x}_{y}.png"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=png, media_type="image/png", headers=headers)


FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


@app.get("/")
def browse_page():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/viewer")
def viewer_page():
    return FileResponse(FRONTEND_DIR / "viewer.html")


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
