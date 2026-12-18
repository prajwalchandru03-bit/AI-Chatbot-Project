#!/usr/bin/env bash
set -euo pipefail

# Build React frontend first so FastAPI can serve frontend/dist
echo "Installing frontend dependencies..."
npm ci --prefix frontend

echo "Building React frontend..."
npm run build --prefix frontend

echo "Installing backend dependencies..."
PYTHON_BIN="$(command -v python3 || command -v python)"
"$PYTHON_BIN" -m pip install --upgrade pip
"$PYTHON_BIN" -m pip install -r backend/requirements.txt

echo "Build complete. Frontend output: frontend/dist"
