import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app


def main():
    schema = app.openapi()

    schema["servers"] = [
        {
            "url": "http://127.0.0.1:8000",
            "description": "Локальный запуск Python-сервера",
        },
        {
            "url": "http://127.0.0.1:8001",
            "description": "Локальный запуск Docker-контейнера",
        },
    ]

    docs_dir = ROOT / "docs"
    docs_dir.mkdir(exist_ok=True)

    output = docs_dir / "openapi.json"
    output.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"OpenAPI documentation saved to: {output}")


if __name__ == "__main__":
    main()
