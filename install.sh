#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

LIGHT_MODE=0
DESKTOP_MODE=0
for arg in "$@"; do
  case "$arg" in
    --light) LIGHT_MODE=1 ;;
    --desktop) DESKTOP_MODE=1 ;;
  esac
done

echo "=== Sportation Installer (macOS / Linux) ==="

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 (3.10+) is required." >&2
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment at .venv..."
  python3 -m venv .venv
fi

.venv/bin/python -m pip install --upgrade pip
echo "Installing sportation-ml and sportation-app..."
.venv/bin/pip install -e ./ml -e ./app

if [ "$LIGHT_MODE" -eq 0 ]; then
  echo "Installing sportation-cv..."
  .venv/bin/pip install -e ./cv
fi

if [ "$DESKTOP_MODE" -eq 1 ]; then
  echo "Installing pywebview for native desktop window mode..."
  .venv/bin/pip install pywebview
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example."
fi

echo ""
echo "Installation complete! Run './start.sh' to launch Sportation Match Analyzer."
