"""M02 — Perceptions et positionnement (`M02-perceptions-et-positionnement.md`).

Incrément E2 : perception = ancre objective, q = o = f_k(x) (§4.1). L'apprentissage
de la réalité, le décalage publicitaire et l'écart de promesse arrivent avec l'incrément E3.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from ..erreurs import ErreurScenario
from ..etat import EtatPerceptions, EtatPortefeuille, figer
from ..registre import Registre
from .contexte import Contexte, Sortie


def f_k(registre: Registre, marche: str, attribut: str, x: float) -> float:
    """Fonction physique -> perception (échelle 1–7) de l'attribut (§4.1)."""
    d = registre.monde["marches"][marche]["attributs"][attribut]
    bas, haut = d["plage"]
    x = min(max(float(x), bas), haut)
    forme = d["f_k"]
    if forme == "lineaire":
        r = (x - bas) / (haut - bas)
    elif forme == "logarithmique":
        r = math.log(x / bas) / math.log(haut / bas)
    elif forme == "racine":
        r = math.sqrt((x - bas) / (haut - bas))
    else:
        raise ErreurScenario(f"forme de f_k inconnue pour {marche}.{attribut} : {forme}")
    return 1.0 + 6.0 * r


def ancres(registre: Registre, portefeuille: EtatPortefeuille) -> dict[str, dict[str, float]]:
    sortie = {}
    for m in portefeuille.actives():
        attributs = registre.monde["marches"][m.marche]["attributs"]
        sortie[m.id] = {k: f_k(registre, m.marche, k, m.attributs[k]) for k in attributs}
    return sortie


def perceptions_depuis_portefeuille(registre: Registre, portefeuille: EtatPortefeuille, prec: EtatPerceptions | None = None) -> EtatPerceptions:
    o = ancres(registre, portefeuille)
    ecart: Mapping[str, float] = {b: 0.0 for b in o}
    return EtatPerceptions(ancres=figer(o), perceptions=figer(o), ecart_promesse=figer(ecart))


def executer(ctx: Contexte) -> Sortie:
    return Sortie(sous_etats={"perceptions": perceptions_depuis_portefeuille(ctx.registre, ctx.courant("portefeuille"))})
