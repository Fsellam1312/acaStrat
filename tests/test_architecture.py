"""Le moteur est une bibliothèque pure : bibliothèque standard, NumPy, SciPy et PyYAML seulement.

Aucune dépendance réseau, web, base de données ou service externe.
"""

import ast
from pathlib import Path

import acastrat.engine

AUTORISES = {"numpy", "scipy", "yaml"}
INTERDITS_STDLIB = {"socket", "http", "urllib", "subprocess", "sqlite3", "asyncio", "random", "time", "datetime"}


def _imports(fichier: Path):
    arbre = ast.parse(fichier.read_text(encoding="utf-8"))
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            for alias in noeud.names:
                yield alias.name.split(".")[0]
        elif isinstance(noeud, ast.ImportFrom) and noeud.level == 0 and noeud.module:
            yield noeud.module.split(".")[0]


def test_imports_du_moteur():
    import sys

    racine = Path(acastrat.engine.__file__).parent
    fichiers = sorted(racine.rglob("*.py"))
    assert fichiers
    for f in fichiers:
        for module in _imports(f):
            if module in {"acastrat", "__future__"}:
                continue
            assert module in AUTORISES or module in sys.stdlib_module_names, f"{f.name} importe {module}"
            assert module not in INTERDITS_STDLIB, f"{f.name} importe {module} (non déterministe ou externe)"
