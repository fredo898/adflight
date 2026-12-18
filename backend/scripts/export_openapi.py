"""Export AdFlight FastAPI OpenAPI 3.1 specification into docs/openapi.json."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402


def main() -> None:
    out_path = ROOT.parent / "docs" / "openapi.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    schema = app.openapi()
    out_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    print(f"Exported OpenAPI {schema.get('openapi')} spec to {out_path} ({len(schema.get('paths', {}))} paths)")


if __name__ == "__main__":
    main()
