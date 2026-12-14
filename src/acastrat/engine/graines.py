"""Graines aléatoires.

Un flux indépendant par (période, flux), dérivé de la graine maîtresse de la
partie par `numpy.random.SeedSequence`. Le code numérique d'un flux est dérivé
de son nom par SHA-256 : il est stable d'une exécution et d'une machine à
l'autre, et ne dépend pas de l'ordre de création des flux.

Exemples de flux : "M01", "M06b", "bot:F3", "etude:E5:dialoq".
"""

from __future__ import annotations

import hashlib

import numpy as np


def code_flux(nom: str) -> int:
    """Entier stable (64 bits) associé au nom d'un flux."""
    return int.from_bytes(hashlib.sha256(nom.encode("utf-8")).digest()[:8], "big")


class Graines:
    """Fabrique de générateurs déterministes pour une partie."""

    def __init__(self, maitresse: int):
        if not isinstance(maitresse, int) or isinstance(maitresse, bool) or maitresse < 0:
            raise ValueError("la graine maîtresse doit être un entier positif ou nul")
        self.maitresse = maitresse

    def sequence(self, periode: int, flux: str) -> np.random.SeedSequence:
        return np.random.SeedSequence(entropy=self.maitresse, spawn_key=(periode, code_flux(flux)))

    def generateur(self, periode: int, flux: str) -> np.random.Generator:
        """Générateur PCG64 propre à (période, flux). Deux appels donnent deux générateurs identiques."""
        return np.random.Generator(np.random.PCG64(self.sequence(periode, flux)))
