"""M03 — Communication et notoriété (`M03-communication-et-notoriete.md`).

- §4.1 expositions par segment et par catégorie de média (efficacité de la recherche,
  débordement, habitudes médias, coût par millier d'expositions, congestion digitale) ;
- §4.2 stock d'actifs médiatiques (adstock par catégorie) ;
- §4.3 notoriété : oubli, acquisition saturante, encombrement (part de voix), plancher clients ;
- §4.4 activation (performance, sans persistance) ;
- §4.5 pression transmise à M04 et dépense média effective transmise à M05 (t+1).
Initiatives traitées ici : programme éducation et grand événement (budget média équivalent).
Aucun aléa.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from ..erreurs import ValeurManquante
from ..etat import EtatCommunication, EtatPortefeuille, figer
from ..monnaie import en_centimes
from ..registre import Registre
from .communs import par_cle, par_segment, segments_du_marche
from .contexte import Contexte, Sortie
from .m02_perceptions import hill
from .m10_environnement import multiplicateur_cout

DIGITAL = "digital_payant"


# ----------------------------------------------------------------------------------------
# Paramètres
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Media:
    adstock: float  # λ_c
    debordement: float  # sp_c
    poids_marque: float  # w_c
    poids_conversion: float  # v_c


def medias(registre: Registre) -> dict[str, Media]:
    sortie = {}
    for c, d in registre.groupe("m03.medias").items():
        manquants = [k for k, v in d.items() if v is None]
        if manquants:
            raise ValeurManquante(f"m03.medias.{c} : valeurs manquantes ({', '.join(manquants)}) : fixez-les dans le scénario")
        sortie[c] = Media(float(d["adstock"]), float(d["debordement"]), float(d["poids_marque"]), float(d["poids_conversion"]))
    return sortie


def efficacite_recherche(registre: Registre, rs: float) -> float:
    """ε^R = 1 + α_R · Hill(rs ; r_50, n_R)."""
    return 1.0 + registre.valeur("m03.alpha_recherche") * hill(
        rs, registre.valeur("m03.r50_efficacite"), registre.valeur("m03.n_efficacite")
    )


def couts_par_mille(registre: Registre, marche: str, ipc: float, depense_digitale_prec: float) -> dict[str, float]:
    """cpe_{c,t} = cpe_{c,0} · IPC, et × (1 + η_d · D_{t−1} / D^ref) pour le digital payant."""
    base = registre.valeur("m03.cpe_initial")
    sortie = {c: float(par_cle(base, c, "m03.cpe_initial")) * ipc for c in registre.monde["categories_media"]}
    if depense_digitale_prec > 0:
        ref = float(par_cle(registre.valeur("m03.depense_digitale_ref"), marche, "m03.depense_digitale_ref")) * ipc
        sortie[DIGITAL] *= 1.0 + registre.valeur("m03.eta_congestion") * depense_digitale_prec / ref
    return sortie


# ----------------------------------------------------------------------------------------
# Entrées d'une marque
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Plan:
    """Dépenses de communication d'une marque pour la période (euros courants)."""

    budget_media: float  # M_b = (1 − rs) · budget
    part_recherche: float  # rs
    segments: Mapping[str, float]  # τ_{b,s}
    medias: Mapping[str, float]  # κ_{b,c}
    budget_direct: float = 0.0  # Bd^dir (performance sur le canal Direct)
    equivalents: tuple[tuple[str, Mapping[str, float], float], ...] = ()  # initiatives : (catégorie, τ, budget)


def plan_depuis_decisions(mix: Mapping[str, Any], fc: Mapping[str, Any] | None) -> Plan:
    pub = mix["pub"]
    return Plan(
        budget_media=(1.0 - pub["part_recherche"]) * pub["budget"],
        part_recherche=pub["part_recherche"],
        segments=dict(pub["segments"]),
        medias=dict(pub["medias"]),
        budget_direct=float(fc["budget_direct"]) if fc else 0.0,
    )


def equivalents_initiatives(
    registre: Registre, types: Sequence[str], segments: Sequence[str], population: Mapping[str, float], ipc: float
) -> tuple[tuple[str, Mapping[str, float], float], ...]:
    """Budgets média équivalents des initiatives (euros de la période 0, indexés).

    - éducation : catégorie contenus, ciblée Étudiants (sans effet si le marché n'a pas ce segment) ;
    - grand événement : catégorie événements, répartie sur le marché au prorata de la population.
    """
    sortie = []
    if "education" in types and "etudiants" in segments:
        sortie.append(("contenus", {"etudiants": 1.0}, float(registre.valeur("m03.initiatives.education")) * ipc))
    if "grand_evenement" in types:
        total = sum(population[s] for s in segments)
        tau = {s: population[s] / total for s in segments}
        sortie.append(("evenements", tau, float(registre.valeur("m03.initiatives.grand_evenement")) * ipc))
    return tuple(sortie)


# ----------------------------------------------------------------------------------------
# §4.1 Pressions par habitant
# ----------------------------------------------------------------------------------------
def pressions(
    registre: Registre,
    plan: Plan,
    segments: Sequence[str],
    population: Mapping[str, float],
    cpe: Mapping[str, float],
    meds: Mapping[str, Media],
) -> dict[str, dict[str, float]]:
    """g_{b,s,c} = M_b · κ_c · τ'_{s,c} · H_{s,c} · ε^R · 1000 / (cpe_c · M_s)."""
    total = sum(population[s] for s in segments)
    poids_pop = {s: population[s] / total for s in segments}
    eps = efficacite_recherche(registre, plan.part_recherche)
    g = {s: {c: 0.0 for c in meds} for s in segments}

    def ajouter(categorie: str, tau: Mapping[str, float], budget: float, efficacite: float) -> None:
        if budget <= 0:
            return
        sp = meds[categorie].debordement
        for s in segments:
            tau_eff = (1.0 - sp) * tau.get(s, 0.0) + sp * poids_pop[s]
            h = float(par_cle(par_segment(registre, "m03.habitudes_medias", s), categorie, f"m03.habitudes_medias.{s}"))
            g[s][categorie] += budget * tau_eff * h * efficacite * 1000.0 / (cpe[categorie] * population[s])

    for c, kappa in sorted(plan.medias.items()):
        ajouter(c, plan.segments, plan.budget_media * kappa, eps)
    for c, tau, budget in plan.equivalents:
        ajouter(c, tau, budget, 1.0)
    return g


# ----------------------------------------------------------------------------------------
# Calcul d'un marché
# ----------------------------------------------------------------------------------------
def calculer_marche(
    registre: Registre,
    marche: str,
    marques: Sequence[str],
    plans: Mapping[str, Plan],
    population: Mapping[str, float],
    ipc: float,
    depense_digitale_prec: float,
    adstock_prec: Mapping[str, Mapping[str, Mapping[str, float]]],
    notoriete_prec: Mapping[str, Mapping[str, float]] | None,
    plancher: Mapping[str, Mapping[str, float]],
    stationnaire: bool = False,
) -> dict[str, Any]:
    """Une période sur un marché.

    `notoriete_prec` = None : période 0, la notoriété n'est pas recalculée (valeurs du scénario).
    `stationnaire` : adstock à l'état stationnaire S = g / (1 − λ) (période 0).
    """
    segments = [s for s in segments_du_marche(registre, marche) if s in population]
    meds = medias(registre)
    cpe = couts_par_mille(registre, marche, ipc, depense_digitale_prec)
    total = sum(population[s] for s in segments)
    g = {b: pressions(registre, plans[b], segments, population, cpe, meds) for b in marques}

    adstock = {}
    for b in marques:
        prec = adstock_prec.get(b, {})
        adstock[b] = {
            s: {
                c: (g[b][s][c] / (1.0 - m.adstock)) if stationnaire else g[b][s][c] + m.adstock * prec.get(s, {}).get(c, 0.0)
                for c, m in meds.items()
            }
            for s in segments
        }
    brute = {b: {s: sum(meds[c].poids_marque * adstock[b][s][c] for c in meds) for s in segments} for b in marques}
    enc = registre.valeur("m03.encombrement")
    xi, g_ref = float(enc["xi"]), float(enc["g_ref"])
    effective = {}
    for b in marques:
        effective[b] = {}
        for s in segments:
            clut = sum(brute[j][s] for j in marques if j != b)
            effective[b][s] = brute[b][s] / (1.0 + xi * clut / g_ref)

    notoriete = {}
    for b in marques:
        if notoriete_prec is None:
            continue
        notoriete[b] = {}
        for s in segments:
            f = float(par_segment(registre, "m03.oubli", s))
            rho = float(par_segment(registre, "m03.rho_sensibilite", s))
            a_tilde = notoriete_prec.get(b, {}).get(s, 0.0) * (1.0 - f)
            a = a_tilde + (1.0 - a_tilde) * (1.0 - math.exp(-rho * effective[b][s]))
            notoriete[b][s] = min(max(a, plancher.get(b, {}).get(s, 0.0)), 1.0)

    act_ref = registre.valeur("m03.act_ref")
    activation = {}
    for b in marques:
        activation[b] = {}
        for s in segments:
            pi_dir = float(par_cle(par_segment(registre, "m01.preferences_canaux", s), "direct", f"m01.preferences_canaux.{s}"))
            y = sum(meds[c].poids_conversion * g[b][s][c] for c in meds)
            y += plans[b].budget_direct * pi_dir * 1000.0 / (cpe[DIGITAL] * population[s])
            activation[b][s] = hill(y / act_ref, 1.0, 1.0)

    return {
        "notoriete": notoriete,
        "activation": activation,
        "adstock": adstock,
        "pression": {b: sum(population[s] / total * effective[b][s] for s in segments) for b in marques},
        "media_effectif": {
            b: en_centimes(plans[b].budget_media * efficacite_recherche(registre, plans[b].part_recherche)) for b in marques
        },
        "depense_digitale": sum(plans[b].budget_media * plans[b].medias.get(DIGITAL, 0.0) + plans[b].budget_direct for b in marques),
    }


def plancher_clients(precedent: Any) -> dict[str, dict[str, float]]:
    """U_{s,b,t−1} : part du segment cliente de b l'an passé (moyenne de H, × éveil)."""
    marche = precedent.sous_etats.get("marche")
    demande = precedent.sous_etats.get("demande")
    if marche is None or demande is None:
        return {}
    sortie: dict[str, dict[str, float]] = {}
    for s, fid in marche.fidelite.items():
        parts = np.asarray(fid.h).mean(axis=0)
        for j, b in enumerate(fid.marques):
            sortie.setdefault(b, {})[s] = float(parts[j + 1]) * float(demande.eveil.get(s, 0.0))
    return sortie


def calculer(
    registre: Registre,
    portefeuille: EtatPortefeuille,
    plans: Mapping[str, Plan],
    population: Mapping[str, float],
    ipc: float,
    prec: EtatCommunication | None,
    plancher: Mapping[str, Mapping[str, float]],
    notoriete_initiale: Mapping[str, Mapping[str, float]] | None = None,
) -> EtatCommunication:
    """Toutes les marques actives. Sans `prec` : période 0 (adstock stationnaire, notoriété du scénario)."""
    par_marche: dict[str, list[str]] = {}
    for m in portefeuille.actives():
        par_marche.setdefault(m.marche, []).append(m.id)
    notoriete, activation, adstock, pression, media, digital = {}, {}, {}, {}, {}, {}
    for marche, marques in sorted(par_marche.items()):
        marques = sorted(marques)
        depense_prec = prec.depense_digitale.get(marche, 0.0) if prec is not None else 0.0
        r = calculer_marche(
            registre, marche, marques, plans, population, ipc, depense_prec,
            prec.adstock if prec is not None else {},
            prec.notoriete if prec is not None else None,
            plancher,
            stationnaire=prec is None,
        )
        if prec is None:
            # Période 0 : la congestion digitale est calculée sur la dépense de la période elle-même.
            r = calculer_marche(registre, marche, marques, plans, population, ipc, r["depense_digitale"], {}, None, plancher, True)
            r["notoriete"] = {b: dict(notoriete_initiale[b]) for b in marques}
        notoriete.update(r["notoriete"])
        activation.update(r["activation"])
        adstock.update(r["adstock"])
        pression.update(r["pression"])
        media.update(r["media_effectif"])
        digital[marche] = r["depense_digitale"]
    return EtatCommunication(
        notoriete=figer(notoriete),
        activation=figer(activation),
        adstock=figer(adstock),
        pression=figer(pression),
        media_effectif=figer(media),
        depense_digitale=figer(digital),
    )


def plans_depuis_formulaires(
    registre: Registre,
    formulaires: Sequence[Mapping[str, Any]],
    portefeuille: EtatPortefeuille,
    population: Mapping[str, float],
    ipc: float,
) -> dict[str, Plan]:
    marches = {m.id: m.marche for m in portefeuille.actives()}
    plans = {}
    for f in formulaires:
        for b, mix in f["mix"].items():
            plan = plan_depuis_decisions(mix, f.get("force_commerciale", {}).get(b))
            types = [i["type"] for i in f.get("initiatives", []) if i["marque"] == b]
            segments = [s for s in segments_du_marche(registre, marches[b]) if s in population]
            plans[b] = dataclasses.replace(plan, equivalents=equivalents_initiatives(registre, types, segments, population, ipc))
    return plans


def executer(ctx: Contexte) -> Sortie:
    formulaires = [d.formulaires for _f, d in sorted(ctx.decisions.items())]
    env = ctx.courant("env")
    population = ctx.courant("demande").population
    portefeuille = ctx.courant("portefeuille")
    etat = calculer(
        ctx.registre,
        portefeuille,
        plans_depuis_formulaires(ctx.registre, formulaires, portefeuille, population, env.ipc),
        population,
        env.ipc * multiplicateur_cout(env.evenements, "medias", ctx.periode),  # coût des médias (IPC, EV-COST)
        ctx.precedent.sous_etat("communication"),
        plancher_clients(ctx.precedent),
    )
    return Sortie(sous_etats={"communication": etat})
