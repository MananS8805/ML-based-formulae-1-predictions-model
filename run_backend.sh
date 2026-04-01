#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8001}"
SEASONS="${SEASONS:-2018-2025}"
DEFAULT_SEASON="${DEFAULT_SEASON:-2026}"
ITERATIONS="${ITERATIONS:-12000}"

find_python() {
  if [[ -n "${PYTHON:-}" ]]; then
    printf '%s\n' "$PYTHON"
    return 0
  fi

  if [[ -x "$BACKEND_DIR/.venv/Scripts/python.exe" ]]; then
    printf '%s\n' "$BACKEND_DIR/.venv/Scripts/python.exe"
    return 0
  fi

  if [[ -x "$BACKEND_DIR/.venv/bin/python" ]]; then
    printf '%s\n' "$BACKEND_DIR/.venv/bin/python"
    return 0
  fi

  if command -v python3 >/dev/null 2>&1; then
    command -v python3
    return 0
  fi

  if command -v python >/dev/null 2>&1; then
    command -v python
    return 0
  fi

  echo "No Python interpreter found. Set PYTHON or create backend/.venv first." >&2
  exit 1
}

PYTHON_BIN="$(find_python)"

run_root_python() {
  "$PYTHON_BIN" "$@"
}

run_backend_python() {
  "$PYTHON_BIN" "$@"
}

artifact_path() {
  printf '%s\n' "$BACKEND_DIR/artifacts/$1"
}

ensure_artifacts() {
  if [[ -f "$(artifact_path xgb_race_predictor.joblib)" ]] \
    && [[ -f "$(artifact_path training_data.parquet)" ]] \
    && [[ -f "$(artifact_path model_metadata.json)" ]]; then
    return 0
  fi

  echo "Artifacts missing. Running offline training first..."
  train_model
}

train_model() {
  run_root_python -m backend.scripts.train_model_offline --seasons "$SEASONS"
}

warm_caches() {
  run_root_python -m backend.scripts.warm_caches --seasons "$SEASONS"
}

startup_validate() {
  run_root_python -m backend.startup
}

start_api() {
  ensure_artifacts
  startup_validate
  cd "$BACKEND_DIR"
  exec "$PYTHON_BIN" -m uvicorn app.main:app \
    --host "$HOST" \
    --port "$PORT"
}

start_dev_api() {
  ensure_artifacts
  startup_validate
  cd "$BACKEND_DIR"
  exec "$PYTHON_BIN" -m uvicorn app.main:app \
    --host "$HOST" \
    --port "$PORT" \
    --reload
}

run_tests() {
  cd "$BACKEND_DIR"
  run_backend_python -m pytest -q
}

benchmark_api() {
  run_backend_python - <<PY
import json
import time

import requests

host = "${HOST}"
if host == "0.0.0.0":
    host = "127.0.0.1"
base_url = f"http://{host}:${PORT}"
payload = {"season": int("${DEFAULT_SEASON}"), "iterations": int("${ITERATIONS}")}

for label, path in [
    ("winner_first", "/predict/winner"),
    ("winner_second", "/predict/winner"),
    ("podium_first", "/predict/podium"),
    ("podium_second", "/predict/podium"),
]:
    start = time.perf_counter()
    response = requests.post(f"{base_url}{path}", json=payload, timeout=30)
    elapsed = time.perf_counter() - start
    body = response.json()
    print(json.dumps({
        "label": label,
        "status": response.status_code,
        "seconds": round(elapsed, 4),
        "round_number": body.get("round_number"),
        "event_name": body.get("event_name"),
    }))
PY
}

usage() {
  cat <<EOF
Usage: bash ./run_backend.sh [command]

Commands:
  train      Build model artifacts offline
  warm       Warm FastF1 and app caches
  startup    Validate artifacts and preload model/data
  api        Start FastAPI in inference mode
  dev        Start FastAPI with --reload
  test       Run backend pytest suite
  bench      Benchmark winner/podium endpoints against a running API
  help       Show this message

Environment overrides:
  HOST=0.0.0.0
  PORT=8001
  SEASONS=2018-2025
  DEFAULT_SEASON=2026
  ITERATIONS=12000
  PYTHON=/custom/python
EOF
}

COMMAND="${1:-api}"

case "$COMMAND" in
  train)
    train_model
    ;;
  warm)
    warm_caches
    ;;
  startup)
    startup_validate
    ;;
  api)
    start_api
    ;;
  dev)
    start_dev_api
    ;;
  test)
    run_tests
    ;;
  bench)
    benchmark_api
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Unknown command: $COMMAND" >&2
    usage
    exit 1
    ;;
esac
