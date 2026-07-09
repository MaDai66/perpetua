#!/usr/bin/env bash
# Cross-platform install (Linux/macOS/Git-Bash). perpetua is pure stdlib.
set -euo pipefail
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python
echo "Using: $($PY --version)"
"$PY" -m pip install -e ".[dev]"
echo "Running tests..."
"$PY" -m pytest -q
echo
echo "Done. Try: $PY examples/demo.py   |   $PY -m perpetua.report"
