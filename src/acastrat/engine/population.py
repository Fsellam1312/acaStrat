"""Population synthétique d'un segment (M01 §4.1).

Chaque segment est représenté par N archétypes de poids égaux. Chaque archétype porte
des écarts individuels fixes, tirés une seule fois par une séquence de Sobol brouillée,
transformée par la fonction quantile normale. Le brouillage est initialisé par le flux
de graines « population:<marché>:<segment> » de la période 0 : la population ne
change pas d'une période à l'autre.
"""

from __future__ import annotations

import dataclasses
import math
import warnings
from functools import lru_cache

import numpy as np
from scipy.special import ndtri
from scipy.stats import qmc

from .graines import Graines


@dataclasses.dataclass(frozen=True)
class Population:
    e: np.ndarray  # (N, K) écarts d'idéal
    eta: np.ndarray  # (N, K + 1) écarts d'importance (attributs, puis prix)
    zeta: np.ndarray  # (N,) écart de prix de réserve

    @property
    def taille(self) -> int:
        return self.e.shape[0]


@lru_cache(maxsize=256)
def _tirer(maitresse: int, marche: str, segment: str, n: int, k: int) -> Population:
    rng = Graines(maitresse).generateur(0, f"population:{marche}:{segment}")
    dimension = 2 * k + 2
    sobol = qmc.Sobol(d=dimension, scramble=True, seed=rng)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # N non puissance de 2 : on tire 2^m points et on garde les N premiers
        u = sobol.random_base2(m=max(1, math.ceil(math.log2(n))))[:n]
    z = ndtri(np.clip(u, 1e-12, 1 - 1e-12))
    arrays = (z[:, :k], z[:, k : 2 * k + 1], z[:, 2 * k + 1])
    for a in arrays:
        a.flags.writeable = False
    return Population(*(np.ascontiguousarray(a) for a in arrays))


def tirer_population(graines: Graines, marche: str, segment: str, n: int, k: int) -> Population:
    pop = _tirer(graines.maitresse, marche, segment, n, k)
    for a in (pop.e, pop.eta, pop.zeta):
        a.flags.writeable = False
    return pop
