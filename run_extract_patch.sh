#!/usr/bin/env bash
set -euo pipefail

# Edit only these variables for normal use.
WSI_PATH="/data/slides/SSMH_BRS_HE_001.i2syntax"
OUTPUT_DIR="./outputs/patches"
X_COORD=49152
Y_COORD=32768
PATCH_SIZE=4096
LEVEL=0

# Optional switches.
ALLOW_PARTIAL=false
OVERWRITE=false
BACKGROUND="255,255,255"
LOG_FILE="./outputs/extract_patch.log"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LD_LIBRARY_PATH="/usr/local/lib:${LD_LIBRARY_PATH:-}"

args=(
  "${SCRIPT_DIR}/extract_wsi_patch.py"
  --input "${WSI_PATH}"
  --output-dir "${OUTPUT_DIR}"
  --x "${X_COORD}"
  --y "${Y_COORD}"
  --patch-size "${PATCH_SIZE}"
  --level "${LEVEL}"
  --background "${BACKGROUND}"
  --log-file "${LOG_FILE}"
)

if [[ "${ALLOW_PARTIAL}" == "true" ]]; then
  args+=(--allow-partial)
fi

if [[ "${OVERWRITE}" == "true" ]]; then
  args+=(--overwrite)
fi

python "${args[@]}"
