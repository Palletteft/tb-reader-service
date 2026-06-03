#!/bin/bash
set -e

echo "Starting tb-reader-service..."

if ! command -v uv >/dev/null 2>&1; then
    echo "Installing uv..."
    pip install uv
fi

uv sync
uv run python main.py
