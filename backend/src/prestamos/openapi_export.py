"""Exporta la especificación OpenAPI de la API a `backend/openapi.json`.

Se ejecuta con `just backend-openapi` (o `just api-generate`, que además regenera los tipos
del frontend). Construye la app sin levantar el lifespan, así que no necesita la base ni un
servidor. El archivo se versiona, y la CI falla si no coincide con el código.
"""

import json
from pathlib import Path

from prestamos.main import create_app

OPENAPI_PATH = Path(__file__).parents[2] / "openapi.json"


def export_openapi(path: Path = OPENAPI_PATH) -> None:
    spec = create_app().openapi()
    # newline="\n": en Windows, write_text escribiría CRLF y el archivo cambiaría en cada SO.
    content = json.dumps(spec, indent=2, ensure_ascii=False) + "\n"
    path.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    export_openapi()
