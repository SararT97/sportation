#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

if [ ! -x ".venv/bin/python" ]; then
  echo "[Sportation] Virtual environment not found. Running ./install.sh..."
  bash ./install.sh
fi

echo "[Sportation] Launching Sportation Match Analyzer on http://127.0.0.1:8000 ..."
exec .venv/bin/python -m sportation_app "$@"
