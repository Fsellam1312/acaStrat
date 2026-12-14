"""M07 — Capacité et coûts du calcul (`M07-capacite-et-couts.md`).

Incrément E2 : plafond de sièges servables K_b = 1,2 · Pl_b (étape 7). Le parc, le cloud,
l'intensité de calcul et les coûts de service arrivent avec l'incrément E5.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..etat import EtatCapacite, figer
from ..registre import Registre
from .contexte import Contexte, Sortie


def plafonds(registre: Registre, formulaires_par_entreprise: Mapping[str, Mapping[str, Any]]) -> dict[str, float]:
    k = float(registre.valeur("m07.depassement_plan"))
    return {
        b: k * float(mix["plan_capacite"])
        for _f, formulaires in sorted(formulaires_par_entreprise.items())
        for b, mix in sorted(formulaires["mix"].items())
    }


def executer_allocation(ctx: Contexte) -> Sortie:
    formulaires = {f: d.formulaires for f, d in ctx.decisions.items()}
    return Sortie(sous_etats={"capacite": EtatCapacite(plafond=figer(plafonds(ctx.registre, formulaires)))})
