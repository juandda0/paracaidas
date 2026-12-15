#!/usr/bin/env bash
cd "$(dirname "$(readlink -f "$0")")" || exit 1
if [ ! -x .venv/bin/python ]; then
  echo "Preparando el entorno por primera vez…"
  uv venv --system-site-packages --python /usr/bin/python3 .venv &&
    uv pip install --python .venv/bin/python -r requirements.txt || exit 1
fi
exec .venv/bin/python -W ignore -m paracaidas "$@"
