# WSI Web Viewer

Philips `.isyntax/.i2syntax` WSI를 브라우저에서 타일로 표시하고, 마우스 좌표 기준 `4096x4096` PNG 패치를 다운로드하는 FastAPI + OpenSeadragon 뷰어입니다.

## 실행

```bash
cd /workspace/Patch-Extractor
export LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"
export PYTHONPATH="/workspace/Dome-DETR:${PYTHONPATH:-}"
python3.11 -m uvicorn web_view.backend.app:app --host 0.0.0.0 --port 8000
```

브라우저에서 `http://localhost:8000`을 엽니다.

- `/` — `WSI/` 폴더의 슬라이드 목록
- `/viewer?slide=<파일명>` — 선택한 WSI 뷰어

현재 저장소의 기본 Python이 Philips binding과 맞지 않으면 `python3.11`처럼 binding이 빌드된 Python을 사용해야 합니다.

## 설정

환경 변수로 기본값을 바꿀 수 있습니다.

```bash
export WSI_DIR=/workspace/Patch-Extractor/WSI
export TILE_SIZE=512
export PATCH_SIZE=4096
export ALLOW_PARTIAL_PATCH=true
export BACKGROUND=255,255,255
```

## API

- `GET /api/slides`: `WSI_DIR` 안의 WSI 파일 목록
- `GET /api/slide/metadata?slide=`: WSI 크기, pyramid level, tile size, patch size 반환
- `GET /api/slide/tile/{level}/{x}/{y}?slide=`: OpenSeadragon 요청 tile PNG 반환
- `GET /api/patch/download?x=&y=&slide=`: level 0 좌표 기준 patch PNG 다운로드

OpenSeadragon 라이브러리는 CDN에서 로드합니다. 완전한 오프라인 환경에서는 해당 파일을 내려받아 `frontend` 아래에 배치하고 `viewer.html`의 script 경로를 바꾸면 됩니다.
