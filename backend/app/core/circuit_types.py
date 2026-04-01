from __future__ import annotations

from typing import Dict

CIRCUIT_TYPE_MAP: Dict[str, str] = {
    "monaco": "Street",
    "singapore": "Street",
    "las vegas": "Street",
    "jeddah": "Street",
    "baku": "Street",
    "miami": "Street",
    "melbourne": "Street",
    "montreal": "Street",
    "silverstone": "Race",
    "suzuka": "Race",
    "hungaroring": "Race",
    "interlagos": "Race",
    "spa": "High-Speed",
    "monza": "High-Speed",
    "red bull ring": "High-Speed",
    "losail": "High-Speed",
    "mexico city": "High-Speed",
}

DEFAULT_CIRCUIT_TYPE = "Race"


def classify_circuit(event_name: str, location: str = "") -> str:
    haystack = f"{event_name} {location}".lower()
    for token, category in CIRCUIT_TYPE_MAP.items():
        if token in haystack:
            return category
    return DEFAULT_CIRCUIT_TYPE
