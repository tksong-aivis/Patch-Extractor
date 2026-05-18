# Patch Extractor

Philips `.isyntax` 또는 `.i2syntax` WSI 파일에서 지정 좌표의 정사각형 RGB PNG 패치를 추출하는 도구입니다.

## 폴더 구성

```text
.
├── extract_wsi_patch.py
├── run_extract_patch.sh
├── requirements.txt
├── ENVIRONMENT_SETUP.md
├── WSI/
├── patch/
└── philips-pathologysdk-2.0-L1-ubuntu20_04_cpp_commercial/
```

- `extract_wsi_patch.py`: 패치 추출 메인 스크립트
- `run_extract_patch.sh`: 자주 쓰는 실행 옵션을 변수로 관리하는 실행 스크립트
- `requirements.txt`: Python 의존성 목록
- `ENVIRONMENT_SETUP.md`: 환경 구성 상세 문서
- `philips-pathologysdk-2.0-L1-ubuntu20_04_cpp_commercial/`: Philips PathologySDK 설치 패키지

## 1. 기본 환경 세팅

Ubuntu 20.04 계열 환경을 권장합니다. 먼저 시스템 패키지를 설치합니다.

```bash
sudo apt-get update
sudo apt-get install -y \
  build-essential \
  python3-dev \
  python3-venv \
  libgl1-mesa-glx \
  libglib2.0-0 \
  libtiff-dev \
  openslide-tools
```

root 컨테이너처럼 `sudo`가 없는 환경에서는 `sudo`를 제거하고 실행합니다.

Python 가상환경을 만들고 패키지를 설치합니다.

```bash
python3 -m venv patch-venv
source patch-venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

## 2. Philips SDK 세팅

`.isyntax`와 `.i2syntax` 파일을 읽으려면 Philips PathologySDK와 `philips_pixel_engine` Python binding이 필요합니다.

### 2.1 Philips PathologySDK 설치

현재 폴더에는 SDK 설치 디렉터리가 포함되어 있어야 합니다.

```text
philips-pathologysdk-2.0-L1-ubuntu20_04_cpp_commercial/
```

아래 명령으로 Philips PathologySDK `.deb` 모듈을 설치합니다.

```bash
cd philips-pathologysdk-2.0-L1-ubuntu20_04_cpp_commercial
bash InstallPathologySDK.sh -y
cd ..
```

설치 스크립트는 `pixelengine`, `eglrendercontext`, `gles2renderbackend`, `gles3renderbackend`, `softwarerenderer` 및 각 dev 패키지를 설치합니다. 의존성 문제가 남으면 다음 명령을 실행합니다.

```bash
sudo apt-get install -f -y
```

### 2.2 Philips PixelEngine Python binding 준비

`extract_wsi_patch.py`는 아래 import가 가능해야 실행됩니다.

```python
from philips_pixel_engine import PixelEngine
```

현재 저장소에는 `philips_pixel_engine/` binding 소스가 포함되어 있지 않을 수 있습니다. 이 경우 다음 중 사용 가능한 방법으로 binding을 준비해야 합니다.

- 기존 프로젝트에서 `philips_pixel_engine/` 디렉터리를 이 저장소로 복사한 뒤 빌드
- Philips SDK C++ header/library와 `pybind11`을 사용해 binding을 빌드
- 이미 빌드된 `philips_pixel_engine` Python package를 현재 가상환경에 설치

binding 소스 디렉터리가 있는 경우 일반적인 빌드 흐름은 다음과 같습니다.

```bash
cd philips_pixel_engine
bash build.sh
cd ..
```

설치 후 import를 확인합니다.

```bash
python -c "from philips_pixel_engine import PixelEngine; print('Philips PixelEngine: OK')"
```

### 2.3 런타임 라이브러리 경로 설정

Philips SDK shared library를 찾지 못하는 경우 `LD_LIBRARY_PATH`를 설정합니다.

```bash
export LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"
```

`run_extract_patch.sh`에는 이 설정이 이미 포함되어 있습니다.

## 3. 실행 방법

### 방법 A: 실행 스크립트 사용

`run_extract_patch.sh` 상단의 변수만 수정한 뒤 실행합니다.

```bash
WSI_PATH="/data/slides/SSMH_BRS_HE_001.i2syntax"
OUTPUT_DIR="./outputs/patches"
X_COORD=49152
Y_COORD=32768
PATCH_SIZE=4096
LEVEL=0
```

실행:

```bash
source patch-venv/bin/activate
bash run_extract_patch.sh
```

### 방법 B: Python 스크립트 직접 실행

```bash
source patch-venv/bin/activate
export LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"

python extract_wsi_patch.py \
  --input ./WSI/sample.i2syntax \
  --output-dir ./patch \
  --x 49152 \
  --y 32768 \
  --patch-size 4096 \
  --level 0 \
  --log-file ./patch/extract_patch.log
```

정상 실행되면 출력 폴더에 다음 형태의 PNG가 생성됩니다.

```text
sample_49152_32768.png
```

## 4. 주요 옵션

```bash
python extract_wsi_patch.py --help
```

- `--input`: 입력 WSI 파일 경로, `.isyntax` 또는 `.i2syntax`
- `--output-dir`: PNG 저장 폴더
- `--x`, `--y`: level 0 기준 패치 좌상단 좌표
- `--patch-size`: 출력 패치 크기, 기본값 `4096`
- `--level`: 추출할 pyramid level, 좌표는 항상 level 0 기준
- `--allow-partial`: 슬라이드 경계를 벗어나는 패치를 배경색으로 채워 저장
- `--background`: partial patch 배경색, 기본값 `255,255,255`
- `--overwrite`: 기존 출력 파일 덮어쓰기
- `--log-file`: 실행 로그 파일 경로

## 5. 환경 확인

설치가 끝난 뒤 아래 명령으로 확인합니다.

```bash
python -c "import numpy; print('NumPy:', numpy.__version__)"
python -c "from PIL import Image; print('Pillow: OK')"
python -c "import cv2; print('OpenCV:', cv2.__version__)"
python -c "from philips_pixel_engine import PixelEngine; print('Philips PixelEngine: OK')"
python extract_wsi_patch.py --help
```

## 6. 자주 나는 오류

### `philips_pixel_engine` import 실패

- Philips PathologySDK 설치가 완료되었는지 확인합니다.
- `philips_pixel_engine` binding이 현재 가상환경에 설치되었는지 확인합니다.
- `pybind11`, `python3-dev`, `build-essential` 설치 여부를 확인합니다.
- `LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"`를 설정한 뒤 다시 실행합니다.

### 입력 파일 open 실패

- 입력 파일 확장자가 `.isyntax` 또는 `.i2syntax`인지 확인합니다.
- WSI 파일 경로와 권한을 확인합니다.
- Philips SDK의 `pixelengine` 모듈이 정상 설치되었는지 확인합니다.

### 출력 파일이 이미 있다는 오류

기존 파일을 덮어쓰려면 `--overwrite` 옵션을 추가하거나, `run_extract_patch.sh`에서 다음 값을 바꿉니다.

```bash
OVERWRITE=true
```

### 슬라이드 경계를 벗어났다는 오류

좌표와 패치 크기를 확인합니다. 경계 밖 영역을 배경색으로 채워 저장하려면 `--allow-partial` 옵션을 사용하거나, `run_extract_patch.sh`에서 다음 값을 바꿉니다.

```bash
ALLOW_PARTIAL=true
```
