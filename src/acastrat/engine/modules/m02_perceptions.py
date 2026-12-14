"""M02 — Perceptions et positionnement (`M02-perceptions-et-positionnement.md`).

- §4.1 ancre objective o = f_k(x) ;
- §4.2 perception de base B : apprentissage de la réalité, accéléré par une campagne sur l'attribut ;
- §4.3 pression relative Π (part de voix sur les budgets média décidés) et qualité du message Qm ;
- §4.4 frein de familiarité F (notoriété de t−1) ;
- §4.5 décalage publicitaire Δ vers l'objectif, retour vers la réalité, borne de crédibilité ;
- §4.6 écart de promesse G (sur-revendication des attributs monotones) ;
- §4.7 coordonnées sur les axes de la carte perceptuelle.
Initiative « certification de sécurité » : B ← o et Δ ← 0 sur l'attribut réglementable.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from ..erreurs import ErreurScenario
from ..etat import EtatPerceptions, EtatPortefeuille, figer
from ..registre import Registre
from .communs import attributs_du_marche, segments_du_marche
from .contexte import Contexte, Sortie


def hill(x: float, x50: float, n: float) -> float:
    """Hill(x ; x50, n) = xⁿ / (x50ⁿ + xⁿ), nulle en 0."""
    if x <= 0:
        return 0.0
    return x**n / (x50**n + x**n)


# ----------------------------------------------------------------------------------------
# §4.1 Ancre objective
# ----------------------------------------------------------------------------------------
def f_k(registre: Registre, marche: str, attribut: str, x: float) -> float:
    """Fonction physique -> perception (échelle 1–7) de l'attribut."""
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


# ----------------------------------------------------------------------------------------
# §4.7 Axes de la carte
# ----------------------------------------------------------------------------------------
def saturations(registre: Registre, marche: str) -> dict[str, dict[str, float]]:
    """Saturations L_{a,·} : axe -> {attribut ou « prix » -> poids}."""
    v = registre.valeur("m02.saturations_axes")
    if marche not in v:
        raise ErreurScenario(f"m02.saturations_axes : aucune saturation pour le marché {marche}")
    axes = registre.monde["marches"][marche]["axes_carte"]
    if set(v[marche]) != set(axes):
        raise ErreurScenario(f"m02.saturations_axes.{marche} : axes attendus {', '.join(axes)}")
    return {a: dict(v[marche][a]) for a in axes}


def prix_de_reference_carte(env: Any, population: Mapping[str, float], segments: Sequence[str]) -> float:
    """Prix central de la carte : moyenne géométrique des prix idéaux, pondérée par la population."""
    poids = np.array([population[s] for s in segments], dtype=float)
    logp = np.array([math.log(env.prix_ideal[s]) for s in segments])
    return math.exp(float(poids @ logp / poids.sum()))


def coordonnees(L: Mapping[str, Mapping[str, float]], q: Mapping[str, float], prix: float, prix_ref: float) -> dict[str, float]:
    """Ax_a = clip( Σ_k L_{a,k} (q_k − 4) + L_{a,prix} · ln(p / p_ref) , −10, 10 )."""
    sortie = {}
    for a, poids in L.items():
        v = sum(w * (q[k] - 4.0) for k, w in poids.items() if k != "prix")
        v += poids.get("prix", 0.0) * math.log(prix / prix_ref)
        sortie[a] = min(max(v, -10.0), 10.0)
    return sortie


# ----------------------------------------------------------------------------------------
# §4.3–4.5 Déplacement publicitaire
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Campagne:
    """Ce que M02 retient des décisions publicitaires d'une marque."""

    budget_media: float  # M_b = (1 − rs) · budget
    part_recherche: float  # rs
    segments: Mapping[str, float]  # τ_{b,s}
    objectifs: Sequence[Mapping[str, Any]]  # [{"dimension", "cible"}]


def campagne_depuis_mix(mix: Mapping[str, Any]) -> Campagne:
    pub = mix["pub"]
    return Campagne(
        budget_media=(1.0 - pub["part_recherche"]) * pub["budget"],
        part_recherche=pub["part_recherche"],
        segments=dict(pub["segments"]),
        objectifs=list(mix["objectifs_perceptuels"]),
    )


def pression_relative(registre: Registre, budget: float, moyenne: float) -> float:
    """Π = Hill(M_b / M̄ ; 1, n_Π)."""
    if moyenne <= 0:
        return 0.0
    return hill(budget / moyenne, 1.0, registre.valeur("m02.n_part_de_voix"))


def ecarts_vises(
    objectifs: Sequence[Mapping[str, Any]],
    courant: Mapping[str, float],
    L: Mapping[str, Mapping[str, float]],
    prix: float,
    prix_ref: float,
) -> dict[str, float]:
    """g_k : écart désiré par attribut. Un objectif sur un axe se traduit le long de ses saturations
    (déplacement de norme minimale) ; la composante prix d'un axe est ignorée."""
    g = {k: 0.0 for k in courant}
    ax = coordonnees(L, courant, prix, prix_ref)
    for o in objectifs:
        d = o["dimension"]
        if d in courant:
            g[d] += o["cible"] - courant[d]
        else:
            poids = {k: w for k, w in L[d].items() if k != "prix"}
            norme2 = sum(w * w for w in poids.values())
            if norme2 > 0:
                for k, w in poids.items():
                    g[k] += w * (o["cible"] - ax[d]) / norme2
    return g


def attributs_vises(objectifs: Sequence[Mapping[str, Any]], L: Mapping[str, Mapping[str, float]], attributs: Sequence[str]) -> set[str]:
    vises = set()
    for o in objectifs:
        d = o["dimension"]
        if d in attributs:
            vises.add(d)
        else:
            vises |= {k for k, w in L[d].items() if k != "prix" and w != 0}
    return vises


def coherence(
    registre: Registre,
    campagne: Campagne,
    ideaux: Mapping[str, Mapping[str, float]],
    axes_ideaux: Mapping[str, Mapping[str, float]],
) -> float:
    """Coh = c_min + (1 − c_min) · exp( − Σ_s τ_{b,s} ‖T_b − z̄_s‖² / h_c² ).

    Sur un axe (échelle −10 à +10), l'écart est ramené à l'échelle 1–7 (facteur 6/20).
    """
    if not campagne.objectifs:
        return 1.0
    c_min = registre.valeur("m02.c_min_coherence")
    h_c = registre.valeur("m02.h_c_coherence")
    distance = 0.0
    for s, tau in campagne.segments.items():
        d2 = 0.0
        for o in campagne.objectifs:
            dim = o["dimension"]
            if dim in ideaux[s]:
                d2 += (o["cible"] - ideaux[s][dim]) ** 2
            else:
                d2 += ((o["cible"] - axes_ideaux[s][dim]) * 6.0 / 20.0) ** 2
        distance += tau * d2
    return c_min + (1.0 - c_min) * math.exp(-distance / (h_c * h_c))


def fraction_realisee(registre: Registre, pi: float, qm: float, notoriete_moyenne: float, nb_dimensions: int) -> float:
    """φ = φ_max · Π · Qm · F · σ_{|D|}, avec F = 1 − χ · ā_{t−1}."""
    if nb_dimensions == 0:
        return 0.0
    f = 1.0 - registre.valeur("m02.chi_familiarite") * notoriete_moyenne
    sigma = 1.0 if nb_dimensions == 1 else registre.valeur("m02.sigma_deux_dimensions")
    return registre.valeur("m02.phi_max") * pi * qm * f * sigma


def qualite_message(registre: Registre, part_recherche: float, coh: float) -> float:
    return hill(part_recherche, registre.valeur("m02.r50_qualite_message"), registre.valeur("m02.n_qualite_message")) * coh


# ----------------------------------------------------------------------------------------
# Calcul d'une période
# ----------------------------------------------------------------------------------------
def importances_du_marche(env: Any, population: Mapping[str, float], segments: Sequence[str], attributs: Sequence[str]) -> dict[str, float]:
    total = sum(population[s] for s in segments)
    return {k: sum(population[s] * env.importances[s][k] for s in segments) / total for k in attributs}


def perceptions_initiales(registre: Registre, portefeuille: EtatPortefeuille, env: Any, population: Mapping[str, float], prix: Mapping[str, float]) -> EtatPerceptions:
    """Période 0 : perception = réalité, aucun décalage publicitaire."""
    o = ancres(registre, portefeuille)
    marches = {m.id: m.marche for m in portefeuille.actives()}
    return EtatPerceptions(
        ancres=figer(o),
        base=figer(o),
        decalage=figer({b: {k: 0.0 for k in v} for b, v in o.items()}),
        perceptions=figer(o),
        ecart_promesse=figer({b: 0.0 for b in o}),
        axes=figer(_axes(registre, env, population, o, prix, marches)),
    )


def _axes(registre, env, population, q, prix, marches) -> dict[str, dict[str, float]]:
    sortie = {}
    for b, m in marches.items():
        segments = [s for s in segments_du_marche(registre, m) if s in population]
        sortie[b] = coordonnees(saturations(registre, m), q[b], prix[b], prix_de_reference_carte(env, population, segments))
    return sortie


def calculer_perceptions(
    registre: Registre,
    env: Any,
    population: Mapping[str, float],
    portefeuille: EtatPortefeuille,
    prec: EtatPerceptions | None,
    notoriete_prec: Mapping[str, Mapping[str, float]],
    campagnes: Mapping[str, Campagne],
    prix: Mapping[str, float],
    certifiees: frozenset[str],
) -> EtatPerceptions:
    o = ancres(registre, portefeuille)
    u0 = registre.valeur("m02.u0_apprentissage")
    r = registre.valeur("m02.r_retour")
    base, decalage, q, promesse, axes = {}, {}, {}, {}, {}
    par_marche: dict[str, list[str]] = {}
    for m in portefeuille.actives():
        par_marche.setdefault(m.marche, []).append(m.id)
    for marche, marques in sorted(par_marche.items()):
        attributs = attributs_du_marche(registre, marche)
        definitions = registre.monde["marches"][marche]["attributs"]
        segments = [s for s in segments_du_marche(registre, marche) if s in population]
        L = saturations(registre, marche)
        prix_ref = prix_de_reference_carte(env, population, segments)
        axes_ideaux = {
            s: coordonnees(L, env.ideaux[s], env.prix_ideal[s], prix_ref) for s in segments
        }
        media = [campagnes[b].budget_media for b in marques]
        moyenne = sum(media) / len(media)
        total_pop = sum(population[s] for s in segments)
        omega = importances_du_marche(env, population, segments, attributs)
        for b in sorted(marques):
            c = campagnes[b]
            notoriete = notoriete_prec.get(b, {})
            a_bar = sum(population[s] * notoriete.get(s, 0.0) for s in segments) / total_pop
            connu = prec is not None and b in prec.base and a_bar > 0
            pi = pression_relative(registre, c.budget_media, moyenne)
            qm = qualite_message(registre, c.part_recherche, coherence(registre, c, env.ideaux, axes_ideaux))
            vises = attributs_vises(c.objectifs, L, attributs)
            B, D = {}, {}
            for k in attributs:
                if connu:
                    u = u0 + (1.0 - u0) * pi * qm * (1.0 if k in vises else 0.0)
                    B[k] = prec.base[b][k] + u * (o[b][k] - prec.base[b][k])
                else:
                    B[k] = o[b][k]
            d_prec = prec.decalage[b] if prec is not None and b in prec.decalage else {k: 0.0 for k in attributs}
            courant = {k: min(max(B[k] + d_prec[k], 1.0), 7.0) for k in attributs}
            g = ecarts_vises(c.objectifs, courant, L, prix[b], prix_ref)
            phi = fraction_realisee(registre, pi, qm, a_bar, len(c.objectifs))
            for k in attributs:
                monotone = definitions[k]["type"] == "monotone"
                borne = registre.valeur("m02.delta_max_monotone" if monotone else "m02.delta_max_interieur")
                D[k] = min(max((1.0 - r) * d_prec[k] + phi * g[k], -borne), borne)
            if b in certifiees:
                for k, d in definitions.items():
                    if d.get("regulable"):
                        B[k], D[k] = o[b][k], 0.0
            qb = {k: min(max(B[k] + D[k], 1.0), 7.0) for k in attributs}
            base[b], decalage[b], q[b] = B, D, qb
            promesse[b] = sum(
                omega[k] * max(0.0, qb[k] - o[b][k]) for k in attributs if definitions[k]["type"] == "monotone"
            )
            axes[b] = coordonnees(L, qb, prix[b], prix_ref)
    return EtatPerceptions(
        ancres=figer(o),
        base=figer(base),
        decalage=figer(decalage),
        perceptions=figer(q),
        ecart_promesse=figer(promesse),
        axes=figer(axes),
    )


def executer(ctx: Contexte) -> Sortie:
    formulaires = [d.formulaires for _f, d in sorted(ctx.decisions.items())]
    com = ctx.precedent.sous_etats.get("communication")
    etat = calculer_perceptions(
        ctx.registre,
        ctx.courant("env"),
        ctx.courant("demande").population,
        ctx.courant("portefeuille"),
        ctx.precedent.sous_etats.get("perceptions"),
        com.notoriete if com is not None else {},
        {b: campagne_depuis_mix(mix) for f in formulaires for b, mix in f["mix"].items()},
        {b: mix["prix"] for f in formulaires for b, mix in f["mix"].items()},
        frozenset(i["marque"] for f in formulaires for i in f["initiatives"] if i["type"] == "certification_securite"),
    )
    return Sortie(sous_etats={"perceptions": etat})
