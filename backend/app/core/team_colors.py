from __future__ import annotations

from typing import Dict

TEAM_COLORS: Dict[str, str] = {
    "ferrari": "#ED1131",
    "mercedes": "#00D7B6",
    "red bull": "#3671C6",
    "red bull racing": "#3671C6",
    "mclaren": "#FF8000",
    "aston martin": "#229971",
    "alpine": "#0090FF",
    "williams": "#005AFF",
    "haas": "#B6BABD",
    "haas f1 team": "#B6BABD",
    "rb": "#6692FF",
    "visa cash app rb": "#6692FF",
    "alphatauri": "#4E7C9B",
    "sauber": "#52E252",
    "stake": "#52E252",
    "kick sauber": "#52E252",
    "audi": "#D5001C",
    "cadillac": "#183A70",
}

DEFAULT_TEAM_COLOR = "#A0A0A0"


def team_color_hex(team_name: str) -> str:
    key = (team_name or "").strip().lower()
    for known_name, color in TEAM_COLORS.items():
        if known_name in key:
            return color
    return DEFAULT_TEAM_COLOR
