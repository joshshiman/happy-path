#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FORCE="${1:-}"

if ! command -v ffmpeg >/dev/null 2>&1; then
  printf 'Error: ffmpeg is required but was not found in PATH.\n' >&2
  printf 'Install it first, for example: brew install ffmpeg\n' >&2
  exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
  printf 'Error: Python 3.11 or newer is required.\n' >&2
  exit 1
fi

if [[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]; then
  VENV_DIR="$ROOT_DIR/.venv-mlx"
  REQUIREMENTS="$ROOT_DIR/requirements-mlx.txt"
  BACKEND="mlx"
else
  VENV_DIR="$ROOT_DIR/.venv"
  REQUIREMENTS="$ROOT_DIR/requirements-pytorch.txt"
  BACKEND="pytorch"
fi

if [[ "$FORCE" == "--force" ]]; then
  rm -rf "$VENV_DIR"
fi

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  python3 -m venv "$VENV_DIR"
  "$VENV_DIR/bin/python" -m pip install --upgrade pip
  "$VENV_DIR/bin/python" -m pip install -r "$REQUIREMENTS"
else
  printf 'Python environment already exists: %s (pass --force to rebuild)\n' "$VENV_DIR"
fi

if [[ "$FORCE" == "--force" || ! -d "$ROOT_DIR/node_modules" ]]; then
  npm install --prefix "$ROOT_DIR"
else
  printf 'Node dependencies already installed: %s\n' "$ROOT_DIR/node_modules"
fi

printf 'Ready: %s\n' "$ROOT_DIR"
printf 'Backend: %s\n' "$BACKEND"
printf 'Python: %s\n' "$VENV_DIR/bin/python"
printf 'Node: %s\n' "$ROOT_DIR/node_modules/.bin"
