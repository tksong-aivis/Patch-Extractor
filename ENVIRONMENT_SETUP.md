# Patch Extractor Environment Setup

이 문서는 `.isyntax` 또는 `.i2syntax` Philips WSI 파일에서 PNG 패치를 추출하기 위한 환경 구성 절차입니다. `/workspace/Dome-DETR/Dome-DETR-TILs/INSTALLATION.md`의 Philips SDK 설치 흐름을 기준으로 작성했습니다.

## 1. Prerequisites

- Ubuntu 20.04 계열 환경 권장
- Python 3.9 이상
- `sudo` 또는 root 권한
- 현재 저장소에 포함된 Philips PathologySDK 패키지

현재 저장소에는 다음 SDK 디렉터리가 있어야 합니다.

```bash
philips-pathologysdk-2.0-L1-ubuntu20_04_cpp_commercial/
```

## 2. System Packages

먼저 기본 빌드 도구와 이미지 처리에 필요한 시스템 패키지를 설치합니다.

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

`sudo`를 사용할 수 없는 컨테이너/root 환경에서는 `sudo`를 제거하고 실행합니다.

## 3. Python Virtual Environment

Python 가상환경을 만들고 활성화합니다.

```bash
python3 -m venv patch-venv
source patch-venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
```

권장 Python 패키지는 다음과 같습니다.

```bash
pip install \
  numpy \
  pillow \
  opencv-python \
  pandas \
  pybind11 \
  tqdm
```

구현 시 `requirements.txt`를 만든다면 아래 내용을 기본값으로 사용할 수 있습니다.

```text
numpy
pillow
opencv-python
pandas
pybind11
tqdm
```

## 4. Philips PathologySDK 설치

`.isyntax`와 `.i2syntax` 파일을 읽으려면 Philips PathologySDK 설치가 필수입니다.

```bash
cd philips-pathologysdk-2.0-L1-ubuntu20_04_cpp_commercial
bash InstallPathologySDK.sh -y
cd ..
```

설치 스크립트는 다음 모듈을 `.deb` 패키지로 설치합니다.

- `pixelengine`
- `eglrendercontext`
- `gles2renderbackend`
- `gles3renderbackend`
- `softwarerenderer`
- 각 모듈의 development package

설치 중 의존성 문제가 발생하면 스크립트 내부에서 `apt-get install -f -y`를 실행합니다. 그래도 실패하면 다음을 수동으로 실행합니다.

```bash
sudo apt-get install -f -y
```

## 5. Philips PixelEngine Python Binding

Python 스크립트에서 Philips SDK를 사용하려면 `philips_pixel_engine` Python binding이 필요합니다. 다른 프로젝트의 설치 문서에서는 다음 흐름을 사용합니다.

```bash
cd philips_pixel_engine
bash build.sh
cd ..
```

현재 저장소에 `philips_pixel_engine/` 디렉터리가 없다면 다음 중 하나를 수행해야 합니다.

- 기존 Dome-DETR 프로젝트에서 `philips_pixel_engine/` binding 디렉터리를 이 저장소로 복사
- Philips SDK C++ header/library를 사용해 pybind11 기반 binding을 추가
- 이미 빌드된 `philips_pixel_engine` Python package가 있다면 현재 가상환경에 설치

설치 후 다음 명령이 성공해야 합니다.

```bash
python -c "from philips_pixel_engine import PixelEngine; print('Philips PixelEngine: OK')"
```

## 6. Runtime Library Path

런타임에서 Philips SDK shared library를 찾지 못하는 경우 `LD_LIBRARY_PATH`를 설정합니다.

```bash
export LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH
```

실행용 `run_extract_patch.sh`에도 같은 설정을 포함하는 것을 권장합니다.

```bash
export LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"
```

## 7. Environment Verification

아래 명령으로 핵심 패키지와 SDK binding을 확인합니다.

```bash
python -c "import numpy; print('NumPy:', numpy.__version__)"
python -c "from PIL import Image; print('Pillow: OK')"
python -c "import cv2; print('OpenCV:', cv2.__version__)"
python -c "from philips_pixel_engine import PixelEngine; print('Philips PixelEngine: OK')"
```

패치 추출 스크립트 구현 후에는 다음도 확인합니다.

```bash
python extract_wsi_patch.py --help
bash run_extract_patch.sh
```

## 8. Troubleshooting

### `philips_pixel_engine` import 실패

- Philips PathologySDK가 먼저 설치되었는지 확인합니다.
- `philips_pixel_engine/` binding이 현재 가상환경에 설치되었는지 확인합니다.
- `pybind11`, `python3-dev`, `build-essential` 설치 여부를 확인합니다.
- `LD_LIBRARY_PATH=/usr/local/lib:$LD_LIBRARY_PATH`를 설정한 뒤 다시 실행합니다.

### `.isyntax` 또는 `.i2syntax` 파일 open 실패

- 입력 파일 확장자가 올바른지 확인합니다.
- Philips SDK 설치 로그에서 `pixelengine` 모듈 설치 성공 여부를 확인합니다.
- WSI 파일 권한과 경로에 공백/특수문자가 있는지 확인합니다.

### PNG 저장은 되지만 크기가 다름

- 실행 옵션의 `--patch-size`가 `4096`인지 확인합니다.
- 좌표가 슬라이드 경계를 벗어나 `--allow-partial` 처리된 것은 아닌지 로그를 확인합니다.
- level 변환 로직이 level 0 좌표 기준으로 적용되는지 확인합니다.

## 9. Recommended Run Flow

환경 설정 후 일반적인 실행 순서는 다음과 같습니다.

```bash
source patch-venv/bin/activate
export LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"
bash run_extract_patch.sh
```

정상 실행 시 `OUTPUT_DIR` 아래에 다음과 같은 PNG 파일이 생성됩니다.

```text
case001_x120000_y84000_s4096_l0.png
```
