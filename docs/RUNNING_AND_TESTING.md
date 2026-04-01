# Running And Testing

This document explains how to start the project, prepare backend artifacts, and validate both the Flutter and FastAPI sides.

## Prerequisites

Frontend:

- Flutter SDK

Backend:

- Python
- backend virtual environment at `backend/.venv`

Optional:

- Git Bash or another Bash-compatible shell if you want to use `run_backend.sh`

## 1. Run The Backend

### Recommended: Bash helper

From the project root:

```bash
bash ./run_backend.sh api
```

What it does:

- checks whether artifacts exist
- trains them if needed
- validates startup
- preloads model/data
- starts Uvicorn

### PowerShell alternative

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

If port `8001` is busy or stuck in `TIME_WAIT`, use:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

If you change the port, update the frontend base URL in the dashboard connection panel.

## 2. Run The Flutter Frontend

From the project root:

```powershell
flutter pub get
flutter run -d chrome
```

Default API base URL in the UI:

- `http://127.0.0.1:8001`

You can change it from the `Pit Wall Connection` panel without rebuilding the app.

## 3. Build Artifacts Explicitly

If you want to train the model yourself before starting the API:

```powershell
.\backend\.venv\Scripts\python.exe -m backend.scripts.train_model_offline --seasons 2018-2025
```

Expected outputs:

- `backend/artifacts/xgb_race_predictor.joblib`
- `backend/artifacts/training_data.parquet`
- `backend/artifacts/model_metadata.json`

## 4. Warm Caches Explicitly

To preload FastF1 and application caches:

```powershell
.\backend\.venv\Scripts\python.exe -m backend.scripts.warm_caches --seasons 2018-2025
```

This is useful after a fresh setup or before benchmarking.

## 5. Validate Startup

To validate artifacts and preload the model without launching the API:

```powershell
.\backend\.venv\Scripts\python.exe -m backend.startup
```

## 6. Backend Tests

Run all backend smoke tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

What is covered:

- `/health`
- CORS preflight
- winner endpoint
- next-race winner path
- podium endpoint
- telemetry endpoint
- preload endpoint
- scenario endpoint

## 7. Frontend Tests

Run Flutter widget tests:

```powershell
flutter test
```

Current smoke coverage:

- dashboard heading renders
- connection panel renders

## 8. Manual API Checks

### Health

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
```

### Winner prediction

```powershell
$body = @{
  season = 2026
  iterations = 12000
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:8001/predict/winner" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body | ConvertTo-Json -Depth 6
```

### Podium prediction

```powershell
$body = @{
  season = 2026
  iterations = 12000
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:8001/predict/podium" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body | ConvertTo-Json -Depth 6
```

### Telemetry

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8001/session/telemetry?season=2026&round_number=1"
```

### Preload

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8001/session/preload?season=2026" `
  -Method Post
```

## 9. Benchmarking

If the API is already running, you can benchmark it with the helper script:

```bash
bash ./run_backend.sh bench
```

The benchmark issues repeated winner and podium requests so you can compare first-hit and cache-hit timings.

## 10. Common Problems

### Problem: `ModuleNotFoundError: No module named 'app'`

Cause:

- Uvicorn was started from the wrong working directory

Fix:

- run from `backend/`
- or use `bash ./run_backend.sh api`

### Problem: `WinError 10048` on port `8001`

Cause:

- port already in use or still in `TIME_WAIT`

Fix:

- wait briefly and retry
- or start on `8002`

### Problem: slow first prediction

Cause:

- artifacts missing
- caches cold
- FastF1 data not warmed yet

Fix:

1. run offline training
2. warm caches
3. restart backend

### Problem: frontend cannot reach backend

Cause:

- backend not running
- wrong host or port
- frontend still pointed at old URL

Fix:

1. check `/health`
2. confirm backend port
3. update the base URL in the connection panel

## 11. Recommended Local Workflow

Daily use:

1. start backend
2. start Flutter app
3. run health check from the dashboard
4. use winner, podium, scenario, and telemetry pages

After code or model changes:

1. rerun backend tests
2. rerun Flutter tests
3. retrain model if feature set or training logic changed
4. warm caches before performance testing
