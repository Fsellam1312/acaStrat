"""M04 — Distribution et force commerciale (`M04-distribution-et-force-commerciale.md`).

Incrément E2 : effectifs et mouvements, prix nets par canal pn = p (1 − δ_c)(1 − m_c).
La couverture vaut 1 dans tous les canaux en attendant sa réponse aux ETP et aux budgets
digitaux (incrément E4) ; elle vaut toujours 1 dans le canal Direct.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..etat import EtatDistribution, figer
from ..registre import Registre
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


def prix_nets(registre: Registre, formulaires_par_entreprise: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, float]]:
    canaux = registre.groupe("m04.canaux")
    return {
        b: {c: mix["prix"] * (1.0 - d["remise"]) * (1.0 - d["frais_marge"]) for c, d in sorted(canaux.items())}
        for _f, formulaires in sorted(formulaires_par_entreprise.items())
        for b, mix in sorted(formulaires["mix"].items())
    }


def couverture_complete(registre: Registre, marques: list[str]) -> dict[str, dict[str, float]]:
    return {b: {c: 1.0 for c in registre.monde["canaux"]} for b in sorted(marques)}


def etat_distribution(registre: Registre, formulaires: Mapping[str, Mapping[str, Any]], effectifs_avant: Mapping[str, Mapping[str, int]] | None) -> EtatDistribution:
    effectifs = effectifs_depuis_decisions(formulaires)
    marques = {f: sorted(d["force_commerciale"]) for f, d in formulaires.items()}
    mouvements = {}
    if effectifs_avant is not None:
        avant = totaux_par_entreprise(effectifs_avant, marques)
        apres = totaux_par_entreprise(effectifs, marques)
        mouvements = {
            f: {
                canal: {"recrues": max(0, apres[f][canal] - avant[f][canal]), "departs": max(0, avant[f][canal] - apres[f][canal])}
                for canal in CANAUX_ETP
            }
            for f in sorted(marques)
        }
    toutes = [b for ms in marques.values() for b in ms]
    return EtatDistribution(
        effectifs=figer(effectifs),
        mouvements=figer(mouvements),
        couverture=figer(couverture_complete(registre, toutes)),
        prix_nets=figer(prix_nets(registre, formulaires)),
    )


def executer(ctx: Contexte) -> Sortie:
    prec: EtatDistribution = ctx.precedent.sous_etat("distribution")
    formulaires = {f: d.formulaires for f, d in ctx.decisions.items()}
    return Sortie(sous_etats={"distribution": etat_distribution(ctx.registre, formulaires, prec.effectifs)})
