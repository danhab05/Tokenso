#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Load .env if present
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

# Ensure DISPLAY/XAUTHORITY for GUI Firefox if not set
if [[ -z "${DISPLAY:-}" ]]; then
  export DISPLAY=":0"
fi
if [[ -z "${XAUTHORITY:-}" ]]; then
  export XAUTHORITY="$HOME/.Xauthority"
fi

# Ensure Xauthority file exists (pyautogui/Xlib expects it)
if [[ ! -f "$XAUTHORITY" ]]; then
  touch "$XAUTHORITY"
fi

# Start a local virtual display if DISPLAY is not available
if [[ "$DISPLAY" == ":0" && ! -S /tmp/.X11-unix/X0 ]]; then
  nohup Xvfb :0 -screen 0 1280x1024x24 -nolisten tcp -ac >/var/log/xvfb-tokenso.log 2>&1 &
  sleep 1
fi

if [[ -z "${PYTHON_BIN:-}" ]]; then
  if [[ -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
    PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python"
  else
    PYTHON_BIN="python3"
  fi
fi
exec "$PYTHON_BIN" main.py
