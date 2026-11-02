#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then
  echo 'First create .venv and install dependencies; see README.md.' >&2
  exit 1
fi
exec .venv/bin/python -m uvicorn guitar_preset.api:app --host 127.0.0.1 --port 8731 --env-file .env
