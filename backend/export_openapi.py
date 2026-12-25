"""Write the API schema that the frontend types are generated from."""

import json
from pathlib import Path

from app.main import create_app

TARGET = Path(__file__).resolve().parents[1] / "frontend" / "openapi.json"

if __name__ == "__main__":
    schema = create_app().openapi()
    TARGET.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET}")
