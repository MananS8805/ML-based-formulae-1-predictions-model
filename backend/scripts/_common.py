from __future__ import annotations

from datetime import datetime, timezone


def parse_seasons_argument(value: str) -> list[int]:
    text = value.strip()
    if not text:
        raise ValueError("Season range cannot be empty.")

    if "-" in text:
        start_text, end_text = text.split("-", maxsplit=1)
        start_year = int(start_text.strip())
        end_year = int(end_text.strip())
        if end_year < start_year:
            raise ValueError("Season range must be ascending.")
        return list(range(start_year, end_year + 1))

    return [int(item.strip()) for item in text.split(",") if item.strip()]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
