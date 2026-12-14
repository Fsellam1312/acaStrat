"""Sérialisation canonique et empreintes (ADR-005).

- Clés triées, aucun espace superflu, flottants en représentation exacte la plus
  courte (`repr`), NaN et infinis interdits.
- Les dataclasses sont sérialisées avec leur nom de type.
- Les tableaux NumPy sont hachés sur (type, forme, octets en ordre C petit-boutiste).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Mapping
from typing import Any

import numpy as np


def en_canonique(objet: Any) -> Any:
    """Convertit un objet du moteur en structure JSON canonique."""
    if objet is None or isinstance(objet, (bool, str, int)):
        return objet
    if isinstance(objet, float):
        if objet != objet or objet in (float("inf"), float("-inf")):
            raise ValueError("valeur non finie dans l'état")
        return objet
    if dataclasses.is_dataclass(objet) and not isinstance(objet, type):
        contenu = {f.name: en_canonique(getattr(objet, f.name)) for f in dataclasses.fields(objet)}
        contenu["__type__"] = type(objet).__name__
        return contenu
    if isinstance(objet, Mapping):
        sortie = {}
        for cle, valeur in objet.items():
            if not isinstance(cle, (str, int)) or isinstance(cle, bool):
                raise TypeError(f"clé non sérialisable : {cle!r}")
            sortie[str(cle)] = en_canonique(valeur)
        return sortie
    if isinstance(objet, (list, tuple)):
        return [en_canonique(v) for v in objet]
    if isinstance(objet, np.ndarray):
        tableau = np.ascontiguousarray(objet)
        return {
            "__ndarray__": tableau.dtype.str,
            "forme": list(tableau.shape),
            "sha256": hashlib.sha256(tableau.astype(tableau.dtype.newbyteorder("<"), copy=False).tobytes()).hexdigest(),
        }
    if isinstance(objet, np.generic):
        return en_canonique(objet.item())
    raise TypeError(f"type non sérialisable dans l'état : {type(objet).__name__}")


def json_canonique(objet: Any) -> str:
    return json.dumps(en_canonique(objet), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def empreinte(objet: Any) -> str:
    """Empreinte SHA-256 de la sérialisation canonique."""
    return hashlib.sha256(json_canonique(objet).encode("utf-8")).hexdigest()
