# Backend Documentation

The backend is a FastAPI service built in a Clean Architecture style. It separates API transport, application orchestration, domain models, and infrastructure details such as FastF1, Ergast, caching, and XGBoost.

## Backend Responsibilities

- ingest historical and current F1 data
- build prediction-ready race frames
- compute feature sets
- load the offline-trained model artifact
- run Monte Carlo simulations
- return frontend-friendly JSON for winner, podium, scenario, and telemetry views

## Layered Architecture

```text
API -> Application -> Domain <- Infrastructure
```

- `api`
  - HTTP routes and schemas
- `application`
  - use cases and service facade
- `domain`
  - business objects and interfaces
- `infrastructure`
  - data providers, repository, cache, and ML implementation

## Core Runtime Entry Points

### `backend/app/main.py`

Role:

- creates the FastAPI application
- enables CORS for browser clients
- registers exception handlers
- exposes `/health`
- wires in route modules
- runs startup preload and artifact validation through FastAPI lifespan

Why it matters:

- this is the HTTP entry point of the backend
- the frontend depends on its CORS behavior and route registration

### `backend/app/startup.py`

Role:

- validates required artifacts
- reads model metadata
- warns if the model is stale
- preloads model/data into memory

Key functions:

- `read_model_metadata`
- `validate_artifacts`
- `preload_model`
- `main`

This file is the operational startup guard that turns the backend into a reliable inference service.

### `backend/startup.py`

Role:

- top-level wrapper that adjusts `sys.path`
- lets startup validation be run from the repo root with `python -m backend.startup`

### `backend/app/bootstrap.py`

Role:

- builds the runtime object graph
- instantiates settings, caches, providers, repository, feature builder, model, use cases, and service facade

Main object:

- `RuntimeBundle`

This is the backend composition root.

## API Layer

### `backend/app/api/dependencies.py`

Role:

- exposes `get_predictor_service()`
- memoizes the service graph with `lru_cache`

This keeps the API layer thin and avoids rebuilding the whole object graph per request.

### `backend/app/api/routes/predict.py`

Role:

- exposes prediction endpoints
- converts domain entities into response models

Endpoints:

- `POST /predict/winner`
- `POST /predict/podium`
- `POST /predict/scenario`

Main helper:

- `_driver_to_response`

### `backend/app/api/routes/session.py`

Role:

- exposes non-prediction runtime endpoints

Endpoints:

- `POST /session/preload`
- `GET /session/telemetry`

Use:

- preload model/data caches
- fetch session-level weather and pace summary

### `backend/app/api/schemas/prediction.py`

Role:

- Pydantic request and response models for prediction endpoints

Main models:

- `PredictionRequest`
- `DriverPredictionResponse`
- `WinnerPredictionResponse`
- `PodiumPredictionResponse`
- `ScenarioWeatherInput`
- `ScenarioDriverInput`
- `ScenarioPredictionRequest`
- `ScenarioPredictionResponse`

### `backend/app/api/schemas/telemetry.py`

Role:

- Pydantic response models for telemetry endpoint

Main models:

- `DriverTelemetryResponse`
- `SessionTelemetryResponse`

## Application Layer

### `backend/app/application/services/predictor_service.py`

Role:

- facade used by the API layer
- adds response caching on top of use cases
- exposes high-level methods the routes can call directly

Main methods:

- `predict_winner`
- `predict_podium`
- `simulate_scenario`
- `session_telemetry`
- `preload`

Important behavior:

- `_predict_cached()` caches winner and podium outputs together for repeated requests in the same TTL window

### `backend/app/application/use_cases/predict_race.py`

Role:

- main race prediction orchestration
- ensures the model artifact is available
- loads historical parquet artifact
- asks the repository for the target race frame
- merges form context
- builds inference features
- runs model prediction
- runs Monte Carlo
- assembles winner, podium, and scenario results

Key behaviors:

- request path never retrains the model
- scenario simulation uses the same model but custom user-provided race conditions
- Monte Carlo applies DNF and Safety Car chaos factors

Important internal methods:

- `predict`
- `preload`
- `simulate_custom_scenario`
- `_prepare_training_dataset`
- `_ensure_model_ready`
- `_merge_form_context`
- `_run_monte_carlo`
- `_to_driver_predictions`

### `backend/app/application/use_cases/session_telemetry.py`

Role:

- simple use case that delegates telemetry retrieval to the repository

## Domain Layer

### `backend/app/domain/entities/prediction.py`

Role:

- dataclasses for the main prediction outputs

Entities:

- `DriverPrediction`
- `WinnerPrediction`
- `PodiumPrediction`
- `ScenarioPrediction`

### `backend/app/domain/entities/telemetry.py`

Role:

- dataclasses for telemetry output

Entities:

- `DriverTelemetry`
- `SessionTelemetrySummary`

### `backend/app/domain/interfaces/data_provider.py`

Role:

- defines what a race data provider must supply to the application layer

Contract methods:

- `build_training_dataset`
- `resolve_round_number`
- `build_prediction_frame`
- `get_session_telemetry`

### `backend/app/domain/interfaces/model_repository.py`

Role:

- defines what the application layer expects from the model implementation

Contract methods:

- `train`
- `is_trained`
- `predict_expected_positions`
- `save`
- `load`

### `backend/app/domain/services/form_index.py`

Role:

- computes the weighted rolling 5-race form index

Important detail:

- more recent races get more weight than older ones in the rolling window

## Core Module

### `backend/app/core/config.py`

Role:

- reads environment variables
- builds strongly typed `Settings`
- ensures cache and artifact directories exist

Important settings:

- training year range
- default season
- Monte Carlo iteration count
- artifact paths
- FastF1 and Ergast cache locations
- request and FastF1 timeouts
- response cache TTL

### `backend/app/core/exceptions.py`

Role:

- custom exception types used across the backend

Exceptions:

- `DataIngestionError`
- `ModelNotTrainedError`
- `PredictionError`

### `backend/app/core/circuit_types.py`

Role:

- classifies tracks into:
  - `Street`
  - `Race`
  - `High-Speed`

Key function:

- `classify_circuit`

### `backend/app/core/team_colors.py`

Role:

- maps constructors to frontend-friendly hex colors

Key function:

- `team_color_hex`

## Infrastructure Layer

### `backend/app/infrastructure/cache/cache_manager.py`

Role:

- disk-backed TTL cache with in-memory hot cache

Main features:

- hashed file keys
- memory + disk reuse
- garbage collection of stale cache files
- generic `get_or_set()` pattern used throughout the backend

### `backend/app/infrastructure/data_sources/ergast_provider.py`

Role:

- HTTP adapter for Ergast
- persistent HTTP caching through `requests_cache`
- fallback source when FastF1 results are incomplete or unavailable

Main methods:

- `_fetch_json`
- `get_race_results`
- `get_qualifying_results`

### `backend/app/infrastructure/data_sources/fastf1_provider.py`

Role:

- adapter around FastF1
- enables FastF1 cache
- loads schedules, race sessions, qualifying sessions, and testing sessions
- extracts weather, compounds, and telemetry summaries

Main methods:

- `get_event_schedule`
- `get_race_session`
- `get_qualifying_session`
- `get_testing_session`
- `_safe_load`
- `weather_summary`
- `dominant_compound_by_driver`
- `driver_telemetry_snapshot`

Important behavior:

- session loading is wrapped with a timeout through a thread-pool future

### `backend/app/infrastructure/ml/feature_builder.py`

Role:

- transforms raw repository frames into model-ready feature sets

Features handled:

- `grid_position`
- `form_index`
- `quali_time_seconds`
- weather features
- `ers_efficiency` (simulated)
- `average_speed_kph`
- `round_number`
- `dominant_compound`
- `circuit_type`

Main methods:

- `prepare_training_dataset`
- `prepare_inference_dataset`
- `_base_cleanup`
- `_fill_defaults`
- `_simulate_ers_efficiency`

### `backend/app/infrastructure/ml/xgboost_model.py`

Role:

- concrete XGBoost model implementation
- builds preprocessing + model pipeline
- saves and loads the trained artifact
- blends model output with grid position using the required `0.375` grid weight

Main methods:

- `_build_pipeline`
- `train`
- `predict_expected_positions`
- `is_trained`
- `save`
- `load`

### `backend/app/infrastructure/repositories/race_repository.py`

Role:

- central data assembly module
- implements the `RaceDataProvider` contract
- merges FastF1 and Ergast data into clean frames for training and inference

Main responsibilities:

- build historical training dataset
- resolve the next upcoming round
- build the upcoming race prediction frame
- extract telemetry summaries
- use testing data and historical fallback roster when qualifying is unavailable

Important methods:

- `build_training_dataset`
- `_build_training_dataset_uncached`
- `_build_event_training_frame`
- `build_prediction_frame`
- `_build_prediction_frame_uncached`
- `resolve_round_number`
- `get_session_telemetry`
- `_extract_race_results_fastf1`
- `_extract_quali_results_fastf1`
- `_extract_testing_pace`
- `_fallback_roster_for_prediction`
- `_filter_completed_events`
- `_event_is_completed`
- `_qualifying_is_available`

This is the heaviest data-engineering component in the backend.

## Operational Scripts

### `backend/scripts/_common.py`

Role:

- shared script helpers for season parsing and UTC timestamps

### `backend/scripts/train_model_offline.py`

Role:

- builds the historical training dataset offline
- writes `training_data.parquet`
- trains XGBoost
- writes `xgb_race_predictor.joblib`
- writes `model_metadata.json`

Use:

- one-time setup
- scheduled retraining

### `backend/scripts/warm_caches.py`

Role:

- warms FastF1 session cache
- warms application-level training and prediction caches
- preloads prediction assets for the configured preload season

### `backend/scripts/update_training_data.py`

Role:

- appends new race data into the parquet dataset
- retrains only when enough new races have accumulated

## Tests

### `backend/tests/conftest.py`

Role:

- disables strict startup behavior during tests
- injects a stub predictor service
- builds a reusable `TestClient`

### `backend/tests/test_api_smoke.py`

Role:

- smoke tests for:
  - health endpoint
  - CORS preflight
  - winner prediction
  - next-race resolution path
  - podium prediction
  - telemetry endpoint
  - preload endpoint
  - scenario simulation

## Artifacts And Reference Files

### `backend/requirements.txt`

Role:

- Python dependency list for the backend runtime and training scripts

### `backend/README.md`

Role:

- backend-focused quick reference for running the API

### `backend/DESIGN.md`

Role:

- design-token export for Stitch / MCP integration
- captures model parameters, team colors, spacing, radius, and typography tokens

### `backend/artifacts/`

Role:

- stores production inference assets generated offline

Files:

- `xgb_race_predictor.joblib`
- `training_data.parquet`
- `model_metadata.json`

## Request Flow Summary

```mermaid
flowchart LR
    A["FastAPI route"] --> B["PredictorService"]
    B --> C["RacePredictionUseCase"]
    C --> D["RaceRepository"]
    C --> E["FeatureBuilder"]
    C --> F["XGBoostPositionModel"]
    D --> G["FastF1Provider"]
    D --> H["ErgastProvider"]
    F --> I["Expected positions"]
    C --> J["Monte Carlo"]
    J --> K["Winner/Podium/Scenario domain objects"]
```
