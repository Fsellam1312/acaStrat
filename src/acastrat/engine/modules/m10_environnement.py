"""M10 — Environnement. Incrément E1 : indexation sur l'inflation (M10 §4.1).

La dérive des besoins, le prix de référence, les prix du calcul et les
événements arrivent avec l'incrément E10.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..etat import EtatEnvironnement
from ..registre import Registre
from .contexte import Contexte, Sortie


def inflation(registre: Registre, periode: int) -> float:
    """Inflation de la période : valeur unique, liste indexée par période (1 = premier tour) ou dictionnaire."""
    v = registre.valeur("m10.inflation")
    if isinstance(v, Mapping):
        return float(v.get(periode, v.get(str(periode), v.get("defaut"))))
    if isinstance(v, Sequence) and not isinstance(v, str):
        return float(v[min(max(periode - 1, 0), len(v) - 1)])
    return float(v)


def environnement_initial(registre: Registre) -> EtatEnvironnement:
    return EtatEnvironnement(inflation=0.0, ipc=1.0, ipc_suivant=1.0 + inflation(registre, 1))


def executer(ctx: Contexte) -> Sortie:
    prec: EtatEnvironnement = ctx.precedent.sous_etat("env")
    ipc = prec.ipc_suivant
    env = EtatEnvironnement(
        inflation=inflation(ctx.registre, ctx.periode),
        ipc=ipc,
        ipc_suivant=ipc * (1.0 + inflation(ctx.registre, ctx.periode + 1)),
    )
    return Sortie(sous_etats={"env": env})
