"""Reglas de dependencias entre las capas de la arquitectura hexagonal."""

from pathlib import Path

import prestamos
from tests.architecture.layers import Violation, find_violations

PACKAGE_ROOT = Path(prestamos.__file__).parent


def write_module(root: Path, relative_path: str, source: str) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def make_package(tmp_path: Path) -> Path:
    root = tmp_path / "prestamos"
    for layer in ("domain", "application", "ports", "adapters"):
        write_module(root, f"{layer}/__init__.py", "")
    write_module(root, "__init__.py", "")
    return root


def test_domain_cannot_import_third_party_packages(tmp_path: Path) -> None:
    root = make_package(tmp_path)
    write_module(root, "domain/item.py", "from sqlalchemy import select\n")

    violations = find_violations(root)

    assert violations == [Violation("prestamos.domain.item", "sqlalchemy")]


def test_domain_can_import_stdlib_and_itself(tmp_path: Path) -> None:
    root = make_package(tmp_path)
    write_module(root, "domain/clock.py", "import datetime\n")
    write_module(
        root,
        "domain/item.py",
        "from dataclasses import dataclass\n"
        "from prestamos.domain.clock import datetime\n"
        "from . import clock\n",
    )

    assert find_violations(root) == []


def test_domain_cannot_import_other_layers(tmp_path: Path) -> None:
    root = make_package(tmp_path)
    write_module(root, "domain/item.py", "from ..adapters import http\n")

    violations = find_violations(root)

    assert violations == [Violation("prestamos.domain.item", "prestamos.adapters")]


def test_application_and_ports_cannot_import_adapters(tmp_path: Path) -> None:
    root = make_package(tmp_path)
    write_module(root, "application/use_case.py", "import prestamos.adapters.persistence\n")
    write_module(root, "ports/repository.py", "from prestamos.adapters import http\n")

    violations = find_violations(root)

    assert violations == [
        Violation("prestamos.application.use_case", "prestamos.adapters.persistence"),
        Violation("prestamos.ports.repository", "prestamos.adapters"),
    ]


def test_real_code_respects_layer_rules() -> None:
    assert find_violations(PACKAGE_ROOT) == []
