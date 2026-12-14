"""M04 — Distribution et force commerciale. Incrément E1 : effectifs et mouvements.

La couverture par canal et les prix nets arrivent avec l'incrément E4.
"""

from __future__ import annotations

from collections.abc import Mapping

from ..etat import EtatDistribution, figer
from .contexte import Contexte, Sortie

CANAUX_ETP = {"grands_comptes": "etp_grands_comptes", "integrateurs": "etp_integrateurs"}


def effectifs_depuis_decisions(formulaires_par_entreprise: Mapping[str, Mapping]) -> dict[str, dict[str, int]]:
    effectifs = {}
    for _f, formulaires in sorted(formulaires_par_entreprise.items()):
        for marque, fc in sorted(formulaires["force_commerciale"].items()):
            effectifs[marque] = {canal: int(fc[cle]) for canal, cle in CANAUX_ETP.items()}
    return effectifs


def totaux_par_entreprise(effectifs: Mapping[str, Mapping[str, int]], marques_par_entreprise: Mapping[str, list[str]]) -> dict[str, dict[str, int]]:
    return {
        f: {canal: sum(effectifs.get(m, {}).get(canal, 0) for m in marques) for canal in CANAUX_ETP}
        for f, marques in sorted(marques_par_entreprise.items())
    }


def executer(ctx: Contexte) -> Sortie:
    prec: EtatDistribution = ctx.precedent.sous_etat("distribution")
    formulaires = {f: d.formulaires for f, d in ctx.decisions.items()}
    effectifs = effectifs_depuis_decisions(formulaires)
    marques = {f: sorted(d["force_commerciale"]) for f, d in formulaires.items()}
    avant = totaux_par_entreprise(prec.effectifs, marques)
    apres = totaux_par_entreprise(effectifs, marques)
    mouvements = {
        f: {
            canal: {"recrues": max(0, apres[f][canal] - avant[f][canal]), "departs": max(0, avant[f][canal] - apres[f][canal])}
            for canal in CANAUX_ETP
        }
        for f in sorted(marques)
    }
    return Sortie(sous_etats={"distribution": EtatDistribution(effectifs=figer(effectifs), mouvements=figer(mouvements))})
