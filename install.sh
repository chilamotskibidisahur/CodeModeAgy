#!/usr/bin/env sh
set -eu

REPO_URL="https://github.com/chilamotskibidisahur/CodeModeAgy.git"
TOOLS_DIR="${HOME}/.gemini/tools"
TARGET_DIR="${TOOLS_DIR}/CodeModeAgy"

mkdir -p "${TOOLS_DIR}"

if [ -d "${TARGET_DIR}/.git" ]; then
  echo "[CodeModeAgy] Updating existing checkout at ${TARGET_DIR} ..."
  git -C "${TARGET_DIR}" pull --ff-only
else
  echo "[CodeModeAgy] Cloning ${REPO_URL} -> ${TARGET_DIR} ..."
  git clone "${REPO_URL}" "${TARGET_DIR}"
fi

PY_BIN="python3"
if ! command -v "${PY_BIN}" >/dev/null 2>&1; then
  PY_BIN="python"
fi

"${PY_BIN}" -u "${TARGET_DIR}/install_antigravity.py" --write "$@"
"${PY_BIN}" -u "${TARGET_DIR}/install_antigravity.py" --doctor
