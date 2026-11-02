#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -s)" != Darwin ]; then
  echo 'This bundled runtime installer supports macOS. Install Ollama from ollama.com for your OS.' >&2
  exit 1
fi
mkdir -p .runtime/ollama .runtime/models
archive=.runtime/ollama-darwin.tgz
checksum=bae29252232b9e1358cf5801a7d65a07442af18fb5467cb68c7fc3711f59c511
if [ ! -x .runtime/ollama/ollama ]; then
  curl -fL https://github.com/ollama/ollama/releases/download/v0.40.13/ollama-darwin.tgz -o "$archive"
  printf '%s  %s\n' "$checksum" "$archive" | shasum -a 256 -c -
  tar -xzf "$archive" -C .runtime/ollama
fi
printf '\nIn one terminal: ./scripts/ollama.sh serve\nThen: ./scripts/ollama.sh pull qwen3.5:4b\n'
