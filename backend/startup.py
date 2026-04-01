from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.startup import main


if __name__ == "__main__":  # pragma: no cover - operational entry point
    raise SystemExit(main())
