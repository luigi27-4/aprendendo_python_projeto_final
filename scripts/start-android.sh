#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then
  printf 'Uso: bash scripts/start-android.sh /caminho/modelo.gguf\n' >&2
  exit 1
fi
server="${HOME}/llama.cpp/build/bin/llama-server"
if [ ! -x "$server" ]; then
  printf 'Compile o llama-server conforme README.md antes de iniciar.\n' >&2
  exit 1
fi
exec "$server" -m "$1" --alias local --host 127.0.0.1 --port 8080 -c 4096 -t 2 -np 1 --jinja
