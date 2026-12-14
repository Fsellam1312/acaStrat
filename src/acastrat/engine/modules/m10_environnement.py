"""M10 — Environnement (`M10-environnement-et-evenements.md`).

Incrément E2 : inflation et indice des prix (§4.1), conjoncture y_t, alternatives
gratuites Φ_t, prix de référence des segments (§4.3). Les idéaux et importances
sont ceux du scénario ; leur dérive et les événements arrivent avec l'incrément E10.
"""

from __future__ import annotations

import math

from ..etat import EtatEnvironnement, figer
from ..registre import Registre
from .communs import par_segment, trajectoire
from .contexte import Contexte, Sortie


def inflation(registre: Registre, periode: int) -> float:
    return trajectoire(registre, "m10.inflation", periode)


def prix_calcul(registre: Registre, periode: int) -> dict[str, float]:
    """Prix du calcul en période t (§4.4) : cloud réservé, achat de parc et exploitation, en € par UC.

    Baisse tendancielle g_c chaque année et saut φ_gen aux générations de GPU annoncées. Le prix
    d'achat du parc par UC est tel qu'à pleine utilisation, sur sa durée de vie, le coût complet
    (amortissement + charge de capital moyenne + exploitation) vaille ratio × cloud réservé (M07 §4.4).
    """
    cloud0 = registre.valeur("m07.cout_cloud_initial", None)
    if cloud0 is None:
        return {}
    opex0 = float(registre.valeur("m07.opex_initial"))
    duree = int(registre.valeur("m07.duree_vie_parc"))
    r = float(registre.valeur("m10.cout_capital_groupe"))
    ratio = float(registre.valeur("m07.ratio_cout_parc_cloud"))
    # coût annuel moyen par € d'achat : 1/durée (amortissement) + r · VNC moyenne (début de période) / prix
    vnc_moyenne = sum(1.0 - a / duree for a in range(duree)) / duree
    parc0 = (ratio * float(cloud0) - opex0) / (1.0 / duree + r * vnc_moyenne)
    facteur = 1.0
    if periode > 0:
        g = float(registre.valeur("m10.baisse_calcul"))
        generations = set(registre.valeur("m10.generations_gpu") or [])
        phi = float(registre.valeur("m10.saut_generation_gpu")) if generations else 0.0
        for t in range(1, periode + 1):
            facteur *= (1.0 - g) * (1.0 - (phi if t in generations else 0.0))
    return {"cloud": float(cloud0) * facteur, "parc": parc0 * facteur, "opex": opex0 * facteur}


def _segments_decrits(registre: Registre) -> list[str]:
    """Segments dont le scénario fournit les besoins (un marché peut ne pas être décrit avant E10)."""
    ideaux = registre.valeur("m10.ideaux_initiaux", None) or {}
    return sorted(ideaux)


def environnement_initial(registre: Registre) -> EtatEnvironnement:
    segments = _segments_decrits(registre)
    ideaux = registre.valeur("m10.ideaux_initiaux", None) or {}
    importances = registre.valeur("m10.importances_initiales", None) or {}
    prix = registre.valeur("m10.prix_ideal_initial", None) or {}
    return EtatEnvironnement(
        inflation=0.0,
        ipc=1.0,
        ipc_suivant=1.0 + inflation(registre, 1),
        croissance_pib=trajectoire(registre, "m10.croissance_pib", 0),
        alternatives_gratuites=trajectoire(registre, "m10.alternatives_gratuites", 0) if segments else 0.0,
        ideaux=figer({s: dict(ideaux[s]) for s in segments}),
        importances=figer({s: dict(importances[s]) for s in segments}),
        prix_ideal=figer({s: float(prix[s]) for s in segments}),
        prix_calcul=figer(prix_calcul(registre, 0)),
        prix_calcul_suivant=figer(prix_calcul(registre, 1)),
    )


def prix_de_reference(registre: Registre, segment: str, precedent: float, pi_t: float, prix_paye: float | None) -> float:
    """ln p̂_t = ln p̂_{t−1} + ζ_π ln(1 + π_t) + d_s + α_ref (ln p̄_{t−1} − ln p̂_{t−1}), variation bornée (§4.3)."""
    zeta = registre.valeur("m10.transmission_inflation")
    d_s = float(par_segment(registre, "m10.pression_prix", segment))
    alpha = registre.valeur("m10.adaptation_prix_ref")
    borne = math.log(1.0 + registre.valeur("m10.variation_prix_ref_max"))
    delta = zeta * math.log(1.0 + pi_t) + d_s
    if prix_paye is not None and prix_paye > 0:
        delta += alpha * (math.log(prix_paye) - math.log(precedent))
    return precedent * math.exp(min(max(delta, -borne), borne))


def executer(ctx: Contexte) -> Sortie:
    registre = ctx.registre
    prec: EtatEnvironnement = ctx.precedent.sous_etat("env")
    marche_prec = ctx.precedent.sous_etats.get("marche")
    prix_payes = marche_prec.prix_payes if marche_prec is not None else {}
    pi_t = inflation(registre, ctx.periode)
    env = EtatEnvironnement(
        inflation=pi_t,
        ipc=prec.ipc_suivant,
        ipc_suivant=prec.ipc_suivant * (1.0 + inflation(registre, ctx.periode + 1)),
        croissance_pib=trajectoire(registre, "m10.croissance_pib", ctx.periode),
        alternatives_gratuites=trajectoire(registre, "m10.alternatives_gratuites", ctx.periode) if prec.ideaux else 0.0,
        ideaux=prec.ideaux,
        importances=prec.importances,
        prix_ideal=figer(
            {s: prix_de_reference(registre, s, p, pi_t, prix_payes.get(s)) for s, p in prec.prix_ideal.items()}
        ),
        prix_calcul=figer(prix_calcul(registre, ctx.periode)),
        prix_calcul_suivant=figer(prix_calcul(registre, ctx.periode + 1)),
    )
    return Sortie(sous_etats={"env": env})
