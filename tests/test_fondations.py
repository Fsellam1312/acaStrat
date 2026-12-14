"""Monnaie, graines et sérialisation canonique."""

import dataclasses
import math

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from acastrat.engine.canonique import empreinte, json_canonique
from acastrat.engine.graines import Graines, code_flux
from acastrat.engine.monnaie import en_centimes, en_euros, multiplier, repartir


def test_en_centimes_arrondi_bancaire():
    assert en_centimes(0.125) == 12  # moitié vers le pair
    assert en_centimes(0.135) == 14
    assert en_centimes(19.99) == 1999
    assert en_euros(1999) == 19.99


@given(st.integers(0, 10**12), st.lists(st.integers(0, 10**6), min_size=1, max_size=20))
def test_repartir_conserve_le_total(total, poids):
    if sum(poids) == 0:
        return
    parts = repartir(total, poids)
    assert sum(parts) == total
    assert all(p >= 0 for p in parts)
    for p, w in zip(parts, poids):
        assert abs(p - total * w / sum(poids)) < 1 + 1e-9


def test_multiplier():
    assert multiplier(100, 1.5) == 150
    assert multiplier(5, 0.5) == 2  # 2,5 -> 2 (pair)


def test_graines_reproductibles_et_independantes():
    g = Graines(42)
    a = g.generateur(1, "M01").random(5)
    b = g.generateur(1, "M01").random(5)
    c = g.generateur(1, "M02").random(5)
    d = g.generateur(2, "M01").random(5)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c) and not np.array_equal(a, d)
    assert code_flux("M01") == code_flux("M01") != code_flux("M02")
    with pytest.raises(ValueError):
        Graines(-1)


def test_valeurs_graines_figees():
    """Régression : la suite aléatoire ne doit pas changer d'une version à l'autre."""
    assert code_flux("M01") == int.from_bytes(__import__("hashlib").sha256(b"M01").digest()[:8], "big")


@dataclasses.dataclass(frozen=True)
class _Exemple:
    a: int
    b: float


def test_serialisation_canonique():
    assert json_canonique({"b": 1, "a": [1.5, None]}) == '{"a":[1.5,null],"b":1}'
    assert empreinte({"x": 1, "y": 2}) == empreinte({"y": 2, "x": 1})
    assert '"__type__":"_Exemple"' in json_canonique(_Exemple(1, 0.1))
    with pytest.raises(ValueError):
        json_canonique({"x": math.nan})
    with pytest.raises(TypeError):
        json_canonique({"x": object()})


def test_tableaux_numpy():
    a = np.arange(6, dtype=np.float64).reshape(2, 3)
    assert empreinte(a) == empreinte(a.copy())
    assert empreinte(a) != empreinte(a.T)
