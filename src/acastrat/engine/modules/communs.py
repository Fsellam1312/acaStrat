"""Lectures de paramètres partagées par les modules."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..erreurs import ValeurManquante
from ..registre import Registre


def par_segment(registre: Registre, cle: str, segment: str) -> Any:
    """Valeur d'un paramètre pour un segment : valeur unique, ou dictionnaire segment -> valeur."""
    v = registre.valeur(cle)
    if isinstance(v, Mapping):
        if segment not in v:
            raise ValeurManquante(f"{cle} : aucune valeur pour le segment {segment}")
        return v[segment]
    return v


def par_cle(valeur: Any, cle: str, contexte: str) -> Any:
    """Élément `cle` d'une valeur qui peut être unique ou détaillée (attribut, canal…)."""
    if isinstance(valeur, Mapping):
        if cle not in valeur:
            raise ValeurManquante(f"{contexte} : aucune valeur pour {cle}")
        return valeur[cle]
    return valeur


def trajectoire(registre: Registre, cle: str, periode: int) -> float:
    """Valeur d'une trajectoire à la période : valeur unique, liste (indice 0 = période 1) ou dictionnaire."""
    v = registre.valeur(cle)
    if isinstance(v, Mapping):
        x = v.get(periode, v.get(str(periode), v.get("defaut")))
        if x is None:
            raise ValeurManquante(f"{cle} : aucune valeur pour la période {periode}")
        return float(x)
    if isinstance(v, Sequence) and not isinstance(v, str):
        return float(v[min(max(periode - 1, 0), len(v) - 1)])
    return float(v)


def segments_du_marche(registre: Registre, marche: str) -> list[str]:
    return list(registre.monde["marches"][marche]["segments"])


def attributs_du_marche(registre: Registre, marche: str) -> list[str]:
    return list(registre.monde["marches"][marche]["attributs"])


def marche_du_segment(registre: Registre, segment: str) -> str:
    for m, d in registre.monde["marches"].items():
        if segment in d["segments"]:
            return m
    raise KeyError(segment)
