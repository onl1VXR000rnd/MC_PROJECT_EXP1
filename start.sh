#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for candidate in python3.13 python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    exec "$candidate" start.py "$@"
  fi
done
echo "error: Python 3.13+ tidak ditemukan. Pasang dari https://www.python.org/downloads/" >&2
exit 1
