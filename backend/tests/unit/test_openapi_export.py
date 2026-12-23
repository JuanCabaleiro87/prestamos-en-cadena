"""Export del OpenAPI a un archivo."""

import json
from pathlib import Path

from prestamos.main import create_app
from prestamos.openapi_export import export_openapi


def test_exports_the_app_spec_with_lf_line_endings(tmp_path: Path) -> None:
    path = tmp_path / "openapi.json"

    export_openapi(path)

    content = path.read_bytes()
    assert b"\r\n" not in content
    assert json.loads(content) == create_app().openapi()
