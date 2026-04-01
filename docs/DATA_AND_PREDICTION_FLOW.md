# Data And Prediction Flow

This document explains how data enters the system, how the model artifacts are created, and how a live prediction request is resolved.

## 1. Offline Training Flow

The system is designed so training happens outside the live HTTP request path.

```mermaid
flowchart TD
    A["train_model_offline.py"] --> B["RaceRepository.build_training_dataset"]
    B --> C["FastF1 schedule + sessions"]
    B --> D["Ergast fallback results"]
    B --> E["Historical event frames"]
    E --> F["Weighted 5-race form index"]
    F --> G["FeatureBuilder.prepare_training_dataset"]
    G --> H["XGBoostPositionModel.train"]
    H --> I["xgb_race_predictor.joblib"]
    E --> J["training_data.parquet"]
    H --> K["model_metadata.json"]
```

### Historical Data Collected

For completed races, the repository attempts to collect:

- race results
- qualifying results
- grid positions
- qualifying times
- dominant tire compound
- weather summary
- telemetry summary such as average speed and average lap time

### Data Sources Used

Primary:

- `FastF1`

Fallback:

- `Ergast`

### Derived Training Features

- `grid_position`
- `form_index`
- `quali_time_seconds`
- `air_temp`
- `track_temp`
- `humidity`
- `wind_speed`
- `rainfall`
- `ers_efficiency`
- `average_speed_kph`
- `round_number`
- `dominant_compound`
- `circuit_type`

### Training Output

The offline script writes:

- model artifact: `xgb_race_predictor.joblib`
- raw historical dataset: `training_data.parquet`
- metadata: `model_metadata.json`

## 2. Startup Warmup Flow

At backend startup:

1. required artifacts are validated
2. metadata is read and staleness is checked
3. the trained model is loaded
4. the historical parquet is prepared for inference
5. the next race prediction frame may be prebuilt

This keeps the live API closer to a pure inference service.

## 3. Runtime Winner/Podium Prediction Flow

```mermaid
flowchart TD
    A["POST /predict/winner or /predict/podium"] --> B["PredictorService"]
    B --> C{"Response cache hit?"}
    C -- Yes --> D["Return cached result"]
    C -- No --> E["RacePredictionUseCase.predict"]
    E --> F["Load model artifact"]
    E --> G["Load training_data.parquet"]
    E --> H["Resolve round number"]
    H --> I["RaceRepository.build_prediction_frame"]
    I --> J["Qualifying / roster / testing pace / weather"]
    E --> K["Merge historical form context"]
    K --> L["FeatureBuilder.prepare_inference_dataset"]
    L --> M["XGBoost expected positions"]
    M --> N["Monte Carlo simulation"]
    N --> O["Winner and podium probabilities"]
    O --> P["WinnerPrediction + PodiumPrediction"]
```

### Next-Race Resolution

If the request omits `round_number`:

- the repository reads the event schedule
- finds the next upcoming event date in the selected season
- uses that round as the prediction target

If all rounds are already in the past, the latest round is used.

### Prediction Frame Assembly

For a target round, the repository attempts:

1. qualifying data from FastF1
2. qualifying data from Ergast
3. fallback roster from historical latest drivers
4. testing pace merge for available speed context
5. weather defaults or race-session weather if event is already completed

## 4. Scenario Simulation Flow

The scenario endpoint does not fetch a real qualifying frame for all inputs. Instead, it accepts user-defined conditions and then reuses the same model + simulation path.

```mermaid
flowchart LR
    A["POST /predict/scenario"] --> B["Custom driver list + weather + chaos inputs"]
    B --> C["Scenario frame"]
    C --> D["Merge historical form context"]
    D --> E["FeatureBuilder"]
    E --> F["XGBoost expected positions"]
    F --> G["Monte Carlo with custom DNF and safety-car settings"]
    G --> H["Scenario ranking response"]
```

Scenario-specific inputs:

- event name
- race laps
- DNF probability per car/lap
- safety car probability per lap
- circuit type
- weather
- custom driver rows

## 5. Telemetry Flow

The telemetry endpoint is simpler than prediction:

1. resolve the event
2. load the race session
3. summarize weather
4. summarize pace by driver
5. return a session telemetry summary

## 6. Caching Strategy

The system uses multiple cache layers.

### FastF1 Cache

Purpose:

- persist downloaded session and schedule data across runs

Location:

- `backend/.cache/fastf1/`

### Ergast HTTP Cache

Purpose:

- persist Ergast responses and avoid repeated HTTP calls

Location:

- `backend/.cache/ergast/`

### Application TTL Cache

Purpose:

- cache preprocessed objects and repeated expensive computations

Examples:

- training dataset builds
- prediction frames
- testing pace extraction
- final winner/podium responses

Location:

- `backend/.cache/app/`

## 7. Model Logic Summary

### Model Type

- `XGBoost Regressor`

The model predicts expected finishing position.

### Grid Weight

Final expected position is blended with grid position using a required `0.375` weight on grid position.

### Form Index

The form index is a rolling 5-race weighted performance signal:

- recent races matter more
- better finishing positions improve the score

### ERS Efficiency

ERS deployment efficiency is simulated from:

- qualifying pace
- speed
- form

### Chaos Factors

Monte Carlo simulation injects:

- DNF probability per car/lap
- Safety Car probability per lap

This turns a single expected finish estimate into win and podium probabilities.

## 8. Failure Modes

Typical backend failure conditions:

- missing model artifact
- missing training parquet
- FastF1 load timeout
- missing qualifying and no fallback roster
- malformed scenario payload

These map to:

- `503` for ingestion/model readiness problems
- `422` for prediction logic problems
