"""M07 — Capacité de calcul, parc GPU et coûts de service (`M07-capacite-et-couts.md`).

Deux temps (§6) :
- étape 7 (M07a, avant le choix) : intensité de calcul et courbe d'expérience (§4.1), parc
  disponible et achat de la période (§4.2), allocation du parc et réservation cloud (§4.3),
  plafond de sièges servables K_b = 1,2 · Pl_b ;
- étape 9 (M07b, après le choix) : calcul utilisé, facturation cloud (engagement 80 %,
  dépassement à la demande), coût du parc (amortissement, charge de capital, exploitation)
  imputé aux marques au prorata de l'usage, capacité inutilisée au niveau de la division,
  surcoût de sécurité, coût unitaire réalisé et estimé pour la période suivante (§4.5).
Aucun aléa. Unités : UC (unités de calcul) ; montants comptables en centimes.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Any

from ..etat import EtatCapacite, EtatPortefeuille, figer
from ..monnaie import en_centimes, multiplier, repartir
from ..registre import Registre
from .communs import par_cle
from .contexte import Contexte, Sortie
from .m10_environnement import prix_calcul


# ----------------------------------------------------------------------------------------
# §4.1 Intensité de calcul
# ----------------------------------------------------------------------------------------
def intensite(registre: Registre, base: float, cumul: float, plan: float) -> float:
    """I = max( I^0 · (Cum* / 100 000)^{log2 LR} , ι · I^0 ), Cum* = max(Cum + Pl/2, C_floor)."""
    cumul_mi = max(cumul + plan / 2.0, float(registre.valeur("m07.cumul_demarrage")))
    exposant = math.log2(float(registre.valeur("m07.taux_apprentissage")))
    i = base * (cumul_mi / float(registre.valeur("m07.volume_reference"))) ** exposant
    return max(i, float(registre.valeur("m07.plancher_intensite")) * base)


def plafonds(registre: Registre, formulaires_par_entreprise: Mapping[str, Mapping[str, Any]]) -> dict[str, float]:
    k = float(registre.valeur("m07.depassement_plan"))
    return {
        b: k * float(mix["plan_capacite"])
        for _f, formulaires in sorted(formulaires_par_entreprise.items())
        for b, mix in sorted(formulaires["mix"].items())
    }


# ----------------------------------------------------------------------------------------
# §4.2 Parc propre
# ----------------------------------------------------------------------------------------
def lot(registre: Registre, periode_achat: int, capacite: float, evenements: Sequence[Any] = ()) -> dict[str, Any]:
    """Lot acheté en `periode_achat` : valeur (centimes) et opex (€ / UC) de sa génération."""
    prix = prix_calcul(registre, periode_achat, evenements)
    return {
        "periode_achat": periode_achat,
        "capacite": float(capacite),
        "valeur": en_centimes(capacite * prix["parc"]),
        "opex": prix["opex"],
    }


def disponible(registre: Registre, l: Mapping[str, Any], periode: int) -> bool:
    """Livré en t_g + 1, disponible 3 ans."""
    return l["periode_achat"] + 1 <= periode <= l["periode_achat"] + int(registre.valeur("m07.duree_vie_parc"))


def annuites(registre: Registre, l: Mapping[str, Any]) -> list[int]:
    """Amortissement linéaire sur la durée de vie, exact au centime (Σ = valeur)."""
    duree = int(registre.valeur("m07.duree_vie_parc"))
    return repartir(int(l["valeur"]), [1] * duree)


def annee(l: Mapping[str, Any], periode: int) -> int:
    """Rang de l'année de disponibilité (0, 1, 2)."""
    return periode - l["periode_achat"] - 1


def valeur_nette_debut(registre: Registre, l: Mapping[str, Any], periode: int) -> int:
    """VNC en début de période : valeur − amortissements des années précédentes."""
    return int(l["valeur"]) - sum(annuites(registre, l)[: annee(l, periode)])


def capacite_disponible(registre: Registre, lots: Sequence[Mapping[str, Any]], periode: int) -> float:
    return sum(l["capacite"] for l in lots if disponible(registre, l, periode))


# ----------------------------------------------------------------------------------------
# §4.3 Allocation et facturation
# ----------------------------------------------------------------------------------------
def allouer(capacite: float, besoins: Mapping[str, float], priorite: Sequence[str]) -> dict[str, float]:
    """Parc attribué à chaque marque : d'abord dans l'ordre de priorité, puis au prorata des besoins."""
    reste = capacite
    sortie = {}
    for b in priorite:
        if b in besoins:
            sortie[b] = min(besoins[b], reste)
            reste -= sortie[b]
    autres = sorted(b for b in besoins if b not in sortie)
    total = sum(besoins[b] for b in autres)
    for b in autres:
        sortie[b] = besoins[b] if total <= reste else besoins[b] * reste / total
    return sortie


def facture_cloud(registre: Registre, prix_reserve: float, reservation: float, utilise: float) -> float:
    """c^res · max(0,8 Rc, min(Ucl, Rc)) + c^dem · max(0, Ucl − Rc), en euros."""
    return sum(detail_cloud(registre, prix_reserve, reservation, utilise).values())


def detail_cloud(registre: Registre, prix_reserve: float, reservation: float, utilise: float) -> dict[str, float]:
    """Facture cloud en deux parts : le calcul utilisé (réservé ou à la demande) et l'engagement non utilisé."""
    engagement = float(registre.valeur("m07.engagement_cloud"))
    prime = float(registre.valeur("m07.prime_demande"))
    utilise_reserve = min(utilise, reservation)
    return {
        "utilise": prix_reserve * utilise_reserve + prix_reserve * (1.0 + prime) * max(0.0, utilise - reservation),
        "engagement": prix_reserve * max(0.0, engagement * reservation - utilise_reserve),
    }


def attribut_securite(registre: Registre, marche: str) -> str | None:
    for k, d in registre.monde["marches"][marche]["attributs"].items():
        if d.get("regulable"):
            return k
    return None


def surcout_securite_unitaire(registre: Registre, marche: str, attributs: Mapping[str, float], ipc: float) -> float:
    """c^sec_m · ((x_sec − 1) / 9)^{n_sec}, en euros par siège (indexé)."""
    k = attribut_securite(registre, marche)
    if k is None:
        return 0.0
    v = registre.valeur("m07.surcout_securite")
    c_sec = float(par_cle(v["c_sec"], marche, "m07.surcout_securite.c_sec"))
    bas, haut = registre.monde["marches"][marche]["attributs"][k]["plage"]
    return c_sec * ipc * ((float(attributs[k]) - bas) / (haut - bas)) ** float(v["n_sec"])


# ----------------------------------------------------------------------------------------
# Étape 7 : préparation
# ----------------------------------------------------------------------------------------
def preparer(
    registre: Registre,
    periode: int,
    formulaires: Mapping[str, Mapping[str, Any]],
    portefeuille: EtatPortefeuille,
    prec: EtatCapacite | None,
    cumul_initial: Mapping[str, float] | None = None,
    parc_initial: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    evenements: Sequence[Any] = (),
) -> EtatCapacite:
    """Intensités, parc, allocation, réservations et plafonds de la période."""
    marques = {m.id: m for m in portefeuille.actives()}
    if prec is None:
        cumul = dict(cumul_initial or {})
    else:
        # une marque modifiée (nouveau projet) ne garde qu'une part de son expérience (χ^tr, §4.1)
        chi = float(registre.valeur("m07.transfert_experience"))
        cumul = {
            b: prec.cumul.get(b, 0.0) * (chi if m.periode_modification == periode else 1.0) for b, m in marques.items()
        }
    intensites, allocation, reservation, parcs, investissement = {}, {}, {}, {}, {}
    for f, d in sorted(formulaires.items()):
        lots = list(parc_initial.get(f, ())) if prec is None else [dict(l) for l in prec.parc.get(f, ())]
        achat = float(d["capacite"]["achat_parc_uc"])
        if achat > 0 and periode > 0:  # pas d'achat en période 0 : le parc initial vient du scénario
            nouveau = lot(registre, periode, achat, evenements)
            lots.append(nouveau)
            investissement[f] = nouveau["valeur"]
        parcs[f] = tuple(lots)
        besoins = {}
        for b, mix in sorted(d["mix"].items()):
            intensites[b] = intensite(registre, marques[b].intensite_base, cumul.get(b, 0.0), float(mix["plan_capacite"]))
            besoins[b] = float(mix["plan_capacite"]) * intensites[b]
        own = allouer(capacite_disponible(registre, lots, periode), besoins, d["capacite"]["priorite"])
        for b, besoin in besoins.items():
            allocation[b] = own[b]
            reservation[b] = besoin - own[b]
    return EtatCapacite(
        plafond=figer(plafonds(registre, formulaires)),
        intensite=figer(intensites),
        cumul=figer(cumul),
        parc=figer(parcs),
        allocation=figer(allocation),
        reservation=figer(reservation),
        investissement=figer(investissement),
    )


def executer_allocation(ctx: Contexte) -> Sortie:
    formulaires = {f: d.formulaires for f, d in ctx.decisions.items()}
    etat = preparer(ctx.registre, ctx.periode, formulaires, ctx.courant("portefeuille"), ctx.precedent.sous_etat("capacite"),
                    evenements=ctx.courant("env").evenements)
    return Sortie(sous_etats={"capacite": etat})


# ----------------------------------------------------------------------------------------
# Étape 9 : règlement
# ----------------------------------------------------------------------------------------
def _poids(x: float) -> int:
    return max(0, round(x))


def regler(
    registre: Registre,
    periode: int,
    capacite: EtatCapacite,
    portefeuille: EtatPortefeuille,
    ventes: Mapping[str, float],
    env: Any,
) -> EtatCapacite:
    """Coûts de service de la période, à partir des sièges servis S_b."""
    prix, suivant = env.prix_calcul, env.prix_calcul_suivant
    o = float(registre.valeur("m07.part_fixe_opex"))
    r = float(registre.valeur("m10.cout_capital_groupe"))
    marques = {m.id: m for m in portefeuille.actives()}
    par_entreprise: dict[str, list[str]] = {}
    for b in sorted(capacite.intensite):
        par_entreprise.setdefault(marques[b].entreprise, []).append(b)

    couts, inutilise, utilisation, unitaire, estime, cumul, servis = {}, {}, {}, {}, {}, dict(capacite.cumul), {}
    for f, bs in sorted(par_entreprise.items()):
        lots = [l for l in capacite.parc.get(f, ()) if disponible(registre, l, periode)]
        cap = sum(l["capacite"] for l in lots)
        uown, ucl, cloud, secu = {}, {}, {}, {}
        for b in bs:
            s = float(ventes.get(b, 0.0))
            servis[b] = s
            u = s * capacite.intensite[b]
            uown[b] = min(u, capacite.allocation[b])
            ucl[b] = u - uown[b]
            cloud[b] = detail_cloud(registre, prix["cloud"], capacite.reservation[b], ucl[b])
            secu[b] = s * surcout_securite_unitaire(registre, marques[b].marche, marques[b].attributs, env.ipc)
        u_tot = sum(uown.values())
        # Coût du parc : part fixe (amortissement, charge de capital, exploitation minimale) et exploitation variable.
        amort = sum(annuites(registre, l)[annee(l, periode)] for l in lots)
        fixe_autres = sum(multiplier(valeur_nette_debut(registre, l, periode), r) for l in lots)
        fixe_autres += en_centimes(sum(o * l["opex"] * l["capacite"] for l in lots))
        variable = en_centimes(sum((1.0 - o) * l["opex"] * u_tot * l["capacite"] / cap for l in lots)) if cap else 0
        poids = [_poids(uown[b]) for b in bs] + [_poids(cap - u_tot)]
        if sum(poids) == 0:
            poids[-1] = 1
        parts_amort = repartir(amort, poids)
        parts_autres = repartir(fixe_autres, poids)
        parts_var = repartir(variable, [_poids(uown[b]) for b in bs]) if variable else [0] * len(bs)
        for i, b in enumerate(bs):
            couts[b] = {
                "cloud": en_centimes(cloud[b]["utilise"]),
                "cloud_engagement": en_centimes(cloud[b]["engagement"]),
                "securite": en_centimes(secu[b]),
                "parc_amortissement": parts_amort[i],
                "parc_autres": parts_autres[i] + parts_var[i],
            }
            total = sum(couts[b].values()) / 100.0
            s = servis[b]
            # Estimation pour t+1 (anti-dumping) : hors engagement cloud inutilisé, qui relève de l'erreur de plan.
            calcul = (couts[b]["cloud"] + couts[b]["parc_amortissement"] + couts[b]["parc_autres"]) / 100.0
            if s > 0:
                unitaire[b] = total / s
                estime[b] = calcul / s * suivant["cloud"] / prix["cloud"] + secu[b] / s * env.ipc_suivant / env.ipc
            else:
                unitaire[b] = 0.0
                estime[b] = estimation_theorique(registre, marques[b], capacite.intensite[b], suivant["cloud"], env.ipc_suivant)
            cumul[b] = cumul.get(b, 0.0) + s
        inutilise[f] = {"amortissement": parts_amort[-1], "autres": parts_autres[-1]}
        utilisation[f] = u_tot / cap if cap else 0.0
    return dataclasses.replace(
        capacite,
        cumul=figer(cumul),
        sieges_servis=figer(servis),
        couts=figer(couts),
        inutilise=figer(inutilise),
        utilisation_parc=figer(utilisation),
        cout_unitaire=figer(unitaire),
        cout_unitaire_estime=figer(estime),
    )


def estimation_theorique(registre: Registre, marque: Any, intensite_: float, prix_cloud: float, ipc: float) -> float:
    """Coût par siège sans historique : calcul au prix du cloud réservé + surcoût de sécurité."""
    return intensite_ * prix_cloud + surcout_securite_unitaire(registre, marque.marche, marque.attributs, ipc)


def executer_reglement(ctx: Contexte) -> Sortie:
    marche = ctx.courant("marche")
    ventes = {b: sum(q for canaux in segs.values() for q in canaux.values()) for b, segs in marche.ventes.items()}
    etat = regler(ctx.registre, ctx.periode, ctx.courant("capacite"), ctx.courant("portefeuille"), ventes, ctx.courant("env"))
    return Sortie(sous_etats={"capacite": etat})


def etat_initial(registre: Registre, scenario: Any, formulaires: Mapping[str, Mapping[str, Any]], portefeuille: EtatPortefeuille, env: Any) -> EtatCapacite:
    """Période 0 : intensités, parc initial et coût unitaire estimé pour la période 1 (sans historique)."""
    parc = {e.id: tuple(lot(registre, l["periode_achat"], l["capacite"], env.evenements) for l in e.parc_initial)
            for e in scenario.entreprises}
    etat = preparer(
        registre, 0, formulaires, portefeuille, None,
        cumul_initial={m.id: m.sieges_cumules for m in scenario.marques}, parc_initial=parc,
    )
    marques = {m.id: m for m in portefeuille.actives()}
    estime = {
        b: estimation_theorique(registre, marques[b], i, env.prix_calcul_suivant["cloud"], env.ipc_suivant)
        for b, i in etat.intensite.items()
    }
    return dataclasses.replace(etat, investissement=figer({}), cout_unitaire_estime=figer(estime))
