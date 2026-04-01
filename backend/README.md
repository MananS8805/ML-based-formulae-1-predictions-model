# F1 Predictor Backend

FastAPI backend for predicting Formula 1 race winners and podium finishers using FastF1 + Ergast ingestion, XGBoost regression, and Monte Carlo simulation.

## Run

```bash
pip install -r backend/requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

Run from:

```bash
cd backend
```

## Endpoints

- `POST /predict/winner`
- `POST /predict/podium`
- `POST /predict/scenario`
- `GET /session/telemetry?season=2026&round_number=1`

Example payload:

```json
{
  "season": 2026,
  "round_number": 1,
  "iterations": 12000
}
```

Auto-next-race payload (recommended):

```json
{
  "season": 2026,
  "iterations": 12000
}
```

If `round_number` is omitted, the API resolves the next upcoming race in the selected season using the FastF1 schedule.

Scenario payload example:

```json
{
  "season": 2026,
  "round_number": 3,
  "event_name": "Custom Wet Monaco",
  "iterations": 12000,
  "race_laps": 78,
  "dnf_probability_per_car_lap": 0.008,
  "safety_car_probability_per_lap": 0.07,
  "circuit_type": "Street",
  "weather": {
    "air_temp": 18,
    "track_temp": 21,
    "humidity": 85,
    "wind_speed": 5,
    "rainfall": 1.0
  },
  "drivers": [
    {
      "driver_code": "LEC",
      "driver_name": "Charles Leclerc",
      "team_name": "Ferrari",
      "grid_position": 1,
      "quali_time_seconds": 71.2,
      "dominant_compound": "INTERMEDIATE"
    },
    {
      "driver_code": "NOR",
      "driver_name": "Lando Norris",
      "team_name": "McLaren",
      "grid_position": 2,
      "quali_time_seconds": 71.5,
      "dominant_compound": "INTERMEDIATE"
    },
    {
      "driver_code": "VER",
      "driver_name": "Max Verstappen",
      "team_name": "Red Bull Racing",
      "grid_position": 3,
      "quali_time_seconds": 71.7,
      "dominant_compound": "INTERMEDIATE"
    }
  ]
}
```

## Tests

Run smoke tests:

```bash
pytest -q
```

## Clean Architecture Layers

- `app/core`: config, constants, errors
- `app/domain`: entities + interfaces + domain services
- `app/infrastructure`: FastF1/Ergast adapters, cache, ML model, repository
- `app/application`: prediction + telemetry use cases and service facade
- `app/api`: FastAPI routing, dependencies, schemas
