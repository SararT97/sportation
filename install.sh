#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

LIGHT_MODE=0
DESKTOP_MODE=0
SKIP_MODELS=0
for arg in "$@"; do
  case "$arg" in
    --light) LIGHT_MODE=1 ;;
    --desktop) DESKTOP_MODE=1 ;;
    --skip-models) SKIP_MODELS=1 ;;
  esac
done

echo "=== Sportation Match Analyzer — Automatic Installer (macOS / Linux) ==="

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 (3.10+) is required." >&2
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "[1/4] Creating virtual environment at .venv..."
  python3 -m venv .venv
fi

.venv/bin/python -m pip install --upgrade pip --quiet

echo "[2/4] Installing sportation-ml and sportation-app..."
.venv/bin/pip install -c constraints.txt -e ./ml -e ./app

if [ "$LIGHT_MODE" -eq 0 ]; then
  if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
    echo "[3/4] NVIDIA GPU detected — installing CUDA PyTorch (cu124) + sportation-cv..."
    .venv/bin/pip install "torch>=2.3.0,<3.0.0" "torchvision>=0.18.0,<1.0.0" --index-url https://download.pytorch.org/whl/cu124
  else
    echo "[3/4] Installing sportation-cv..."
  fi
  .venv/bin/pip install -c constraints.txt -e ./cv
else
  echo "[3/4] Light mode enabled: skipping CV & PyTorch."
fi

if [ "$DESKTOP_MODE" -eq 1 ]; then
  echo "Installing pywebview for native desktop window mode..."
  .venv/bin/pip install pywebview
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
fi

if [ "$LIGHT_MODE" -eq 0 ] && [ "$SKIP_MODELS" -eq 0 ] && [ ! -f "cv/models/player_detection.pt" ]; then
  echo "[4/4] Downloading official YOLO model weights (~165 MB, one-time)..."
  .venv/bin/python -m sportation_cv download-models --models-dir ./cv/models || \
    echo "Warning: Model download skipped. You can download them inside the UI under 'Models & System'."
else
  echo "[4/4] Models and environment ready."
fi

echo ""
echo "Installation complete! Run './start.sh' to launch Sportation Match Analyzer."
