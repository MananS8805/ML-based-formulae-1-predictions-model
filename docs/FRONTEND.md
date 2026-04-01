# Frontend Documentation

The frontend is a Flutter dashboard that lets the user connect to the backend, run race predictions, simulate custom scenarios, and inspect telemetry summaries.

## Frontend Stack

- `Flutter`
- `Material 3`
- `http` package for backend communication
- custom typography with `Orbitron` and `Rajdhani`

## Frontend Design Goals

- feel closer to the official F1 app than a generic admin panel
- keep backend connection visible and editable
- make prediction workflows task-oriented instead of exposing raw JSON
- show probability-heavy information in a scannable racing-style format

## Source File Inventory

### `lib/main.dart`

Role:

- app entry point
- calls `runApp(const F1PredictorApp())`

This file is intentionally minimal so app boot logic stays centralized in `app.dart`.

### `lib/src/app.dart`

Role:

- defines the root `MaterialApp`
- configures theme, fonts, colors, input styling, button styling, and tabs
- renders the main dashboard shell
- stores and edits the backend base URL
- runs backend health checks

Main widgets:

- `F1PredictorApp`
  - root widget
  - creates global theme and home page
- `PredictorDashboardPage`
  - main dashboard stateful shell
  - owns the selected base URL and health-check state
- `_HeaderBanner`
  - top hero banner with product title and season pill
- `_ConnectionPanel`
  - base URL text input
  - Apply URL button
  - Health Check button

State managed here:

- `_baseUrl`
- `_checkingHealth`
- `_healthStatus`

This is the frontend composition root. Every page receives the resolved backend base URL from here.

### `lib/src/pages/winner_page.dart`

Role:

- sends a winner prediction request to `/predict/winner`
- lets the user choose season, round, next-race mode, and iteration count
- renders the projected winner plus a Top 10 contender board

Main widgets:

- `WinnerPage`
- `_WinnerResult`

Behavior:

- if `Use Next Race` is enabled, the page omits `round_number`
- backend resolves the next upcoming round for the selected season
- response is rendered as:
  - one highlighted winner tile
  - one Top 10 leaderboard

### `lib/src/pages/podium_page.dart`

Role:

- sends a podium request to `/predict/podium`
- renders a podium spotlight and a Top 10 challenger board

Main widgets:

- `PodiumPage`
- `_PodiumResult`
- `_PodiumSpotlightTile`

Behavior:

- same request controls as the winner page
- shows the top 3 with dedicated P1/P2/P3 spotlight tiles
- also surfaces a broader Top 10 board for context

### `lib/src/pages/scenario_page.dart`

Role:

- sends custom scenario payloads to `/predict/scenario`
- lets the user define weather, race chaos, circuit type, and custom driver rows

Main widgets:

- `ScenarioPage`
- `_ScenarioResult`
- `DriverEditorCard`
- `DriverFormControllers`

Behavior:

- initializes with sample Monaco wet-race inputs
- allows adding and removing drivers
- serializes each driver row into the backend scenario request shape
- shows returned ranking as driver probability tiles

This page is the manual sandbox for what-if simulation.

### `lib/src/pages/telemetry_page.dart`

Role:

- fetches `/session/telemetry`
- displays weather summary and per-driver pace information

Main widgets:

- `TelemetryPage`
- `_TelemetryResult`

Behavior:

- inputs: season and round
- output:
  - weather chips
  - driver rows with speed, average lap time, compound, and stints

### `lib/src/services/f1_api_client.dart`

Role:

- wraps HTTP GET and POST calls to the backend
- normalizes the backend base URL
- decodes JSON responses
- converts non-2xx responses into readable exceptions

Key responsibilities:

- add `http://` if the user omitted a scheme
- remove trailing slashes
- throw `HTTP <status>: <detail>` style exceptions when backend returns errors

This is the only direct networking component in the frontend.

### `lib/src/widgets/common.dart`

Role:

- shared UI building blocks
- shared numeric parsing and color helpers

Main reusable widgets:

- `SectionCard`
  - consistent card shell used across the dashboard
- `QueryShell`
  - standard page layout with controls, CTA, error text, and result area
- `PlaceholderResult`
  - empty state for pages before the first request
- `Top10Leaderboard`
  - reusable table-like Top 10 board
- `DriverProbabilityTile`
  - reusable driver summary tile
- `ProbabilityBar`
  - progress-bar style probability row

Shared helpers:

- `smallNumberField`
- `smallDecimalField`
- `smallTextField`
- `toInt`
- `toDouble`
- `toNullableDouble`
- `parseHexColor`
- `rajdhaniStyle`
- `orbitronStyle`

This file is the frontend’s shared UI toolkit.

## Data Flow

```mermaid
flowchart LR
    A["User enters inputs"] --> B["Page builds payload"]
    B --> C["F1ApiClient sends HTTP request"]
    C --> D["FastAPI backend"]
    D --> E["JSON response"]
    E --> F["Page-specific result widget"]
```

## Styling And Assets

Typography:

- `Orbitron` for headings, titles, and telemetry labels
- `Rajdhani` for body copy, controls, and race board text

Theme direction:

- dark, broadcast-inspired palette
- Ferrari red as the primary accent
- strong contrast with dark card surfaces
- badges, pills, and tab styling to mimic motorsport telemetry dashboards

## Frontend Tests

### `test/widget_test.dart`

Role:

- simple smoke test
- verifies the dashboard renders the main heading and connection panel

This test confirms the root app shell still builds successfully after UI changes.

## Platform Folders

The Flutter platform folders provide packaging and runtime shells:

- `android/`
- `ios/`
- `linux/`
- `macos/`
- `web/`
- `windows/`

They are mostly generated infrastructure. The product logic for the frontend lives in `lib/`.
