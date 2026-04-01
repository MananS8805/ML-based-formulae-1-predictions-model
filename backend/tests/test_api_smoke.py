from __future__ import annotations


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"


def test_health_preflight_options(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "*"


def test_predict_winner_smoke(client):
    response = client.post(
        "/predict/winner",
        json={"season": 2026, "round_number": 1, "iterations": 12000},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["winner"]["driver_code"] == "VER"
    assert payload["winner"]["team_color_hex"] == "#3671C6"
    assert payload["simulated_iterations"] == 12000


def test_predict_winner_without_round_uses_next(client):
    response = client.post(
        "/predict/winner",
        json={"season": 2026, "iterations": 12000},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["round_number"] == 7


def test_predict_podium_smoke(client):
    response = client.post(
        "/predict/podium",
        json={"season": 2026, "round_number": 1, "iterations": 12000},
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["podium"]) == 3
    assert payload["podium"][1]["driver_code"] == "LEC"


def test_session_telemetry_smoke(client):
    response = client.get("/session/telemetry", params={"season": 2026, "round_number": 1})
    assert response.status_code == 200
    payload = response.json()
    assert payload["event_name"] == "Australian Grand Prix"
    assert payload["drivers"][0]["dominant_compound"] == "MEDIUM"


def test_session_preload_smoke(client):
    response = client.post("/session/preload", params={"season": 2026})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["season"] == 2026


def test_predict_custom_scenario_smoke(client):
    response = client.post(
        "/predict/scenario",
        json={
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
                "rainfall": 1.0,
            },
            "drivers": [
                {
                    "driver_code": "LEC",
                    "driver_name": "Charles Leclerc",
                    "team_name": "Ferrari",
                    "grid_position": 1,
                    "quali_time_seconds": 71.2,
                    "dominant_compound": "INTERMEDIATE",
                },
                {
                    "driver_code": "NOR",
                    "driver_name": "Lando Norris",
                    "team_name": "McLaren",
                    "grid_position": 2,
                    "quali_time_seconds": 71.5,
                    "dominant_compound": "INTERMEDIATE",
                },
                {
                    "driver_code": "VER",
                    "driver_name": "Max Verstappen",
                    "team_name": "Red Bull Racing",
                    "grid_position": 3,
                    "quali_time_seconds": 71.7,
                    "dominant_compound": "INTERMEDIATE",
                },
            ],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["event_name"] == "Custom Wet Monaco"
    assert payload["race_laps"] == 78
    assert len(payload["ranking"]) == 3
    assert payload["ranking"][0]["driver_code"] == "LEC"
