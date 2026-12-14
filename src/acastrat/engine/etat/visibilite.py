"""Étiquettes de visibilité (`08-modele-de-donnees.md` §3.3).

Chaque champ d'un sous-état ou d'une sortie du moteur porte une étiquette.
Un champ sans étiquette est une erreur : aucune donnée n'est visible par défaut.
"""

from __future__ import annotations

import dataclasses
from typing import Any

PUBLIC = "public"
PRIVE = "prive"  # visible par l'entreprise propriétaire (clé = identifiant d'entreprise ou de marque)
EXACT_DECLARE = "exact_declare"
CONSOLE = "console"

ETIQUETTES = frozenset({PUBLIC, PRIVE, EXACT_DECLARE, CONSOLE})


def champ(visibilite: str, **kwargs: Any) -> Any:
    """`dataclasses.field` avec une étiquette de visibilité obligatoire."""
    if visibilite not in ETIQUETTES:
        raise ValueError(f"étiquette de visibilité inconnue : {visibilite!r}")
    metadata = dict(kwargs.pop("metadata", {}))
    metadata["visibilite"] = visibilite
    return dataclasses.field(metadata=metadata, **kwargs)


def etiquette(classe: type, nom_champ: str) -> str:
    for f in dataclasses.fields(classe):
        if f.name == nom_champ:
            return f.metadata["visibilite"]
    raise KeyError(nom_champ)


def champs_sans_etiquette(classe: type) -> list[str]:
    return [f.name for f in dataclasses.fields(classe) if f.metadata.get("visibilite") not in ETIQUETTES]
