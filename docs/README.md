# Documentation Index

This folder documents the full F1 Predictor system: repository layout, frontend, backend, data flow, and testing.

## Documents

### 1. Project Map

- [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md)
- Top-level repository layout
- Flutter and backend folder map
- Where assets, scripts, artifacts, and tests live

### 2. Frontend

- [`FRONTEND.md`](FRONTEND.md)
- Flutter architecture
- Pages, shared widgets, API client, fonts, and test coverage

### 3. Backend

- [`BACKEND.md`](BACKEND.md)
- Clean Architecture layers
- FastAPI routes, use cases, domain entities, repositories, providers, ML, scripts, and artifacts

### 4. Data + Prediction Flow

- [`DATA_AND_PREDICTION_FLOW.md`](DATA_AND_PREDICTION_FLOW.md)
- Offline training flow
- Runtime inference flow
- Scenario simulation flow
- Cache and artifact lifecycle

### 5. Running + Testing

- [`RUNNING_AND_TESTING.md`](RUNNING_AND_TESTING.md)
- How to start the project
- How to train and warm the backend
- How to test frontend and backend
- Common local troubleshooting steps

## Suggested Reading Order

1. Project Structure
2. Frontend
3. Backend
4. Data And Prediction Flow
5. Running And Testing

## Scope

The docs focus on:

- the handwritten application code in `lib/` and `backend/`
- generated Flutter platform folders only at a high level
- the operational scripts and artifacts needed to run the system reliably

Package marker files such as `__init__.py` are mentioned where useful, but they are not treated as business-logic components unless they do real work.
