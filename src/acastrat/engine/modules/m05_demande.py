"""M05 — Demande de catégorie (`M05-demande-de-categorie.md`).

Population des segments (§4.1), attrait des alternatives gratuites V0 (§4.2), demande primaire
publicitaire (§4.3), diffusion de Codeq (§4.4, modèle de Bass généralisé avec influence entre
segments) et potentiel P = M · A (§4.5). Sur un marché établi, A = 1. Effets des événements M10 :
montée du gratuit (EV-FREE, sur V0) et accélérateur d'adoption Codeq (EV-CODEQ, sur l'éveil spontané).
"""

from __future__ import annotations

from collections.abc import Mapping

from ..etat import EtatDemande, EtatEnvironnement, figer
from ..registre import Registre
from .communs import marche_du_segment, par_segment, segments_du_marche
from .contexte import Contexte, Sortie
from .m10_environnement import acceleration_codeq, saut_gratuit


def statut_marche(registre: Registre, marche: str) -> str:
    return registre.monde["marches"][marche]["statut_marche"]


def eveil_initial(registre: Registre, segment: str) -> float:
    return 1.0 if statut_marche(registre, marche_du_segment(registre, segment)) == "etabli" else 0.0


def attrait_exterieur(registre: Registre, segment: str, v0_ref: float, env: EtatEnvironnement, periode: int = 0) -> float:
    """V0 = V0^ref + κ_s Φ_{s,t} + ζ_s max(0, ȳ − y_t) ; Φ_{s,t} = trajectoire + sauts EV-FREE en vigueur."""
    v0 = v0_ref
    phi = env.alternatives_gratuites + saut_gratuit(env.evenements, segment, periode)
    if phi:
        v0 += float(par_segment(registre, "m05.kappa_gratuit", segment)) * phi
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


def diffusion(
    registre: Registre,
    marche: str,
    eveil: Mapping[str, float],
    usage: Mapping[str, float],
    stimulation: float,
    acceleration: float = 1.0,
) -> dict[str, float]:
    """A_{s,t} = A + (1 − A) · min(h_max, p_s X_{t−1} + q_s Σ_{s'} W_{s,s'} U_{s',t−1}) (§4.4).

    `usage` : taux d'usage U_{s',t−1} ; `stimulation` : X_{t−1} ; `acceleration` : EV-CODEQ (sur p_s).
    La matrice du registre est donnée par influenceur (lignes) : W_{s,s'} = influence de s' sur s.
    """
    h_max = float(registre.valeur("m05.diffusion_max"))
    w = registre.valeur("m05.influence_segments")
    sortie = {}
    for s in segments_du_marche(registre, marche):
        if s not in eveil:
            continue
        p = float(par_segment(registre, "m05.bass_innovation", s))
        q = float(par_segment(registre, "m05.bass_imitation", s))
        bouche = sum(float(w.get(s2, {}).get(s, 0.0)) * u for s2, u in usage.items())
        taux = min(h_max, p * stimulation * acceleration + q * bouche)
        sortie[s] = min(1.0, eveil[s] + (1.0 - eveil[s]) * taux)
    return sortie


def _usage_et_stimulation(ctx: Contexte, marche: str, pression: float) -> tuple[dict[str, float], float]:
    """U_{s',t−1} (sièges achetés / population, en t−1) et X_{t−1} (§4.4)."""
    registre = ctx.registre
    dem = ctx.precedent.sous_etat("demande")
    port = ctx.precedent.sous_etats.get("portefeuille")
    vend = ctx.precedent.sous_etats.get("marche")
    usage = {}
    for s in segments_du_marche(registre, marche):
        m = dem.population.get(s, 0.0)
        sieges = sum(sum(par_seg.get(s, {}).values()) for par_seg in vend.ventes.values()) if vend is not None else 0.0
        usage[s] = sieges / m if m > 0 else 0.0
    present = port is not None and any(m.marche == marche for m in port.actives())
    if not present:
        x = float(registre.valeur("m05.eveil_sans_marque"))
    else:
        e50 = float(par_segment(registre, "m05.pub_primaire_e50", marche))
        x = 1.0 + (pression / (e50 + pression) if pression > 0 else 0.0)
    return usage, x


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
    for marche in sorted(registre.monde["marches"]):
        if statut_marche(registre, marche) == "etabli":
            continue
        usage, x = _usage_et_stimulation(ctx, marche, pression[marche])
        eveil.update(diffusion(registre, marche, prec.eveil, usage, x, acceleration_codeq(env.evenements, ctx.periode)))
    demande = EtatDemande(
        population=figer(population),
        eveil=figer(eveil),
        potentiel=figer({s: population[s] * eveil[s] for s in population}),
        v0=figer({s: attrait_exterieur(registre, s, v, env, ctx.periode) for s, v in prec.v0_ref.items()}),
        v0_ref=prec.v0_ref,
    )
    return Sortie(sous_etats={"demande": demande})
