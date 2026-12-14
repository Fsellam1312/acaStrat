"""M05 — Demande de catégorie (`M05-demande-de-categorie.md`).

Incrément E2 : population des segments (§4.1), attrait des alternatives gratuites V0 (§4.2),
potentiel P = M · A (§4.5). Sur Dialoq, A = 1. La diffusion de Codeq (§4.4) et les
événements arrivent avec l'incrément E10 ; jusque-là, A reste à sa valeur initiale (0 sur Codeq).
La demande primaire publicitaire (§4.3) s'applique dès que M03 produit une dépense effective.
"""

from __future__ import annotations

from ..etat import EtatDemande, EtatEnvironnement, figer
from ..registre import Registre
from .communs import marche_du_segment, par_segment
from .contexte import Contexte, Sortie


def statut_marche(registre: Registre, marche: str) -> str:
    return registre.monde["marches"][marche]["statut_marche"]


def eveil_initial(registre: Registre, segment: str) -> float:
    return 1.0 if statut_marche(registre, marche_du_segment(registre, segment)) == "etabli" else 0.0


def attrait_exterieur(registre: Registre, segment: str, v0_ref: float, env: EtatEnvironnement) -> float:
    """V0 = V0^ref + κ_s Φ_t + ζ_s max(0, ȳ − y_t)."""
    v0 = v0_ref
    if env.alternatives_gratuites:
        v0 += float(par_segment(registre, "m05.kappa_gratuit", segment)) * env.alternatives_gratuites
    ecart = registre.valeur("m10.croissance_pib_ref") - env.croissance_pib
    if ecart > 0:
        v0 += float(par_segment(registre, "m05.zeta_recession", segment)) * ecart
    return v0


def croissance(registre: Registre, segment: str, env: EtatEnvironnement, pression_industrie: float) -> float:
    """g = g^base + ε (y − ȳ) + g^pub, bornée à [g_min, g_max] (§4.1)."""
    g = float(par_segment(registre, "m05.tendance", segment))
    ecart = env.croissance_pib - registre.valeur("m10.croissance_pib_ref")
    if ecart:
        g += float(par_segment(registre, "m05.elasticite_conjoncture", segment)) * ecart
    if pression_industrie > 0:
        marche = marche_du_segment(registre, segment)
        g_max = float(registre.valeur("m05.pub_primaire_max")[marche])
        e50 = float(par_segment(registre, "m05.pub_primaire_e50", marche))
        g += g_max * pression_industrie / (e50 + pression_industrie)
    return min(max(g, registre.valeur("m05.croissance_min")), registre.valeur("m05.croissance_max"))


def demande_initiale(registre: Registre, env: EtatEnvironnement, v0_ref: dict[str, float] | None = None) -> EtatDemande:
    """Période 0. `v0_ref` est calibré ensuite par M01 (pénétration de référence)."""
    population = {s: float(v) for s, v in (registre.valeur("m05.population_initiale", None) or {}).items()}
    eveil = {s: eveil_initial(registre, s) for s in population}
    v0_ref = v0_ref or {}
    return EtatDemande(
        population=figer(population),
        eveil=figer(eveil),
        potentiel=figer({s: population[s] * eveil[s] for s in population}),
        v0=figer({s: attrait_exterieur(registre, s, v0_ref[s], env) for s in v0_ref}),
        v0_ref=figer(v0_ref),
    )


def ancre_v0(registre: Registre, segment: str, v0_periode_0: float, env: EtatEnvironnement) -> float:
    """V0^ref tel que V0 de la période 0 égale la valeur calibrée."""
    return v0_periode_0 - (attrait_exterieur(registre, segment, 0.0, env))


def _pression_industrie(ctx: Contexte, marche: str) -> float:
    """E_{m,t−1} : dépense média effective de l'industrie par habitant du marché, en t−1 (en euros)."""
    com = ctx.precedent.sous_etats.get("communication")
    port = ctx.precedent.sous_etats.get("portefeuille")
    dem = ctx.precedent.sous_etat("demande")
    if com is None or port is None:
        return 0.0
    depense = sum(v for b, v in com.media_effectif.items() if any(m.id == b and m.marche == marche for m in port.marques))
    habitants = sum(v for s, v in dem.population.items() if marche_du_segment(ctx.registre, s) == marche)
    return depense / 100.0 / habitants if depense and habitants else 0.0


def executer(ctx: Contexte) -> Sortie:
    registre = ctx.registre
    env: EtatEnvironnement = ctx.courant("env")
    prec: EtatDemande = ctx.precedent.sous_etat("demande")
    pression = {m: _pression_industrie(ctx, m) for m in registre.monde["marches"]}
    population = {
        s: m * (1.0 + croissance(registre, s, env, pression[marche_du_segment(registre, s)]))
        for s, m in prec.population.items()
    }
    eveil = dict(prec.eveil)
    demande = EtatDemande(
        population=figer(population),
        eveil=figer(eveil),
        potentiel=figer({s: population[s] * eveil[s] for s in population}),
        v0=figer({s: attrait_exterieur(registre, s, v, env) for s, v in prec.v0_ref.items()}),
        v0_ref=prec.v0_ref,
    )
    return Sortie(sous_etats={"demande": demande})
