#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export OLLAMA_MODELS="$PWD/.runtime/models"
export OLLAMA_HOST=127.0.0.1:11434
export OLLAMA_NO_CLOUD=1
exec .runtime/ollama/ollama "$@"
