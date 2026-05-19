#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Edit only these variables for normal use.
WSI_PATH="${SCRIPT_DIR}/WSI/SSMH_BRS_HE_004.i2syntax"
OUTPUT_DIR="${SCRIPT_DIR}/patch"
X_COORD=58258
Y_COORD=29962
PATCH_SIZE=4096
LEVEL=0

# Optional switches.
ALLOW_PARTIAL=false
OVERWRITE=false
BACKGROUND="255,255,255"
LOG_FILE="${OUTPUT_DIR}/extract_patch.log"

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
