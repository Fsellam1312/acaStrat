"""Montants monétaires.

Tous les montants comptables sont des **entiers en centimes d'euro**, pour une
comptabilité exacte « au centime ». Les décisions sont saisies en euros ; la
conversion arrondit au centime le plus proche (arrondi bancaire, au pair).
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_EVEN, Decimal
from numbers import Real


def _decimal(valeur: Real | str) -> Decimal:
    if isinstance(valeur, bool):
        raise TypeError("un booléen n'est pas un montant")
    if isinstance(valeur, int):
        return Decimal(valeur)
    if isinstance(valeur, float):
        d = Decimal(repr(valeur))
    else:
        d = Decimal(str(valeur))
    if not d.is_finite():
        raise ValueError(f"montant non fini : {valeur!r}")
    return d


def en_centimes(euros: Real | str) -> int:
    """Convertit un montant en euros en centimes entiers (arrondi au pair)."""
    return int((_decimal(euros) * 100).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def en_euros(centimes: int) -> float:
    """Conversion pour l'affichage et la saisie (jamais pour la comptabilité)."""
    return centimes / 100


def multiplier(centimes: int, facteur: Real) -> int:
    """centimes × facteur, arrondi au centime (au pair). Exact et déterministe."""
    produit = Decimal(centimes) * _decimal(facteur)
    return int(produit.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def repartir(total: int, poids: Sequence[int]) -> list[int]:
    """Répartit `total` centimes au prorata de `poids` (entiers ≥ 0).

    Méthode du plus fort reste, départage par l'ordre des éléments : le résultat
    est exact (somme = total), déterministe, et chaque part est ≤ son poids
    quand total ≤ somme des poids.
    """
    if total < 0 or any(p < 0 for p in poids):
        raise ValueError("répartition de montants négatifs")
    somme = sum(poids)
    if somme == 0:
        if total:
            raise ValueError("impossible de répartir un montant non nul sur des poids nuls")
        return [0] * len(poids)
    parts = [total * p // somme for p in poids]
    restes = [total * p % somme for p in poids]
    manque = total - sum(parts)
    ordre = sorted(range(len(poids)), key=lambda i: (-restes[i], i))
    for i in ordre[:manque]:
        parts[i] += 1
    return parts
