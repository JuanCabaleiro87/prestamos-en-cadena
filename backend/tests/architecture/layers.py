"""Verificador de las reglas de dependencias entre capas.

Lee los imports de cada módulo con `ast`, sin ejecutar el código, y aplica las reglas:

- `domain` solo importa la biblioteca estándar y el propio `domain`.
- `application` y `ports` no importan `adapters`.
"""

import ast
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Violation:
    module: str
    imported: str


def find_violations(package_root: Path) -> list[Violation]:
    """Devuelve los imports prohibidos del paquete, ordenados por módulo."""
    package = package_root.name
    violations: list[Violation] = []
    for path in sorted(package_root.rglob("*.py")):
        module = _module_name(package_root, path)
        layer = _layer_of(module)
        for imported in _imports_of(path, module):
            if not _is_allowed(package, layer, imported):
                violations.append(Violation(module, imported))
    return violations


def _module_name(package_root: Path, path: Path) -> str:
    parts = list(path.relative_to(package_root.parent).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _layer_of(module: str) -> str | None:
    parts = module.split(".")
    return parts[1] if len(parts) > 1 else None


def _imports_of(path: Path, module: str) -> Iterator[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    is_package = path.name == "__init__.py"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield _resolve_from_import(node, module, is_package=is_package)


def _resolve_from_import(node: ast.ImportFrom, module: str, *, is_package: bool) -> str:
    if node.level == 0:
        return node.module or ""
    # Un import relativo parte del paquete que contiene al módulo.
    base = module.split(".") if is_package else module.split(".")[:-1]
    base = base[: len(base) - (node.level - 1)]
    return ".".join([*base, node.module] if node.module else base)


def _is_within(imported: str, module: str) -> bool:
    return imported == module or imported.startswith(f"{module}.")


def _is_allowed(package: str, layer: str | None, imported: str) -> bool:
    if layer == "domain":
        top_level = imported.split(".", maxsplit=1)[0]
        return top_level in sys.stdlib_module_names or _is_within(imported, f"{package}.domain")
    if layer in {"application", "ports"}:
        return not _is_within(imported, f"{package}.adapters")
    return True
