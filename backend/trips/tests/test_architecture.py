"""The domain layer imports only the standard library and itself."""

import ast
import sys
from pathlib import Path

DOMAIN = Path(__file__).resolve().parent.parent / "domain"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_domain_imports_only_the_standard_library():
    offenders = {}
    for path in DOMAIN.glob("*.py"):
        outside = {n for n in _imports(path) if n not in sys.stdlib_module_names}
        if outside:
            offenders[path.name] = sorted(outside)
    assert offenders == {}


def test_domain_uses_only_relative_imports_within_trips():
    for path in DOMAIN.glob("*.py"):
        assert "trips" not in _imports(path), path.name


def test_api_does_not_import_providers():
    api = DOMAIN.parent / "api"
    for path in api.glob("*.py"):
        tree = ast.parse(path.read_text())
        modules = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        assert not any(m.startswith("trips.providers") for m in modules), path.name
