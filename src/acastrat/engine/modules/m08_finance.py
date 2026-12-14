"""M08 — Finance, budget et indice.

- Étape 0 (M08a) : jeu de décisions par défaut, écrêtage des prix (±30 %),
  calcul des engagements couverts par le budget et coupes automatiques (§4.4).
- Étape 11 (M08b) : écritures du grand livre, compte de résultat, budget de t+1 (§4.3).

Prêts, indice et chiffre d'affaires arrivent avec les incréments E2 et E7.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from types import SimpleNamespace
from typing import Any

from .. import grand_livre as gl
from ..decisions import normaliser, reconduction
from ..decisions.schema import lire_portefeuille
from ..erreurs import ErreurDecision
from ..etat import (
    DecisionsAppliquees,
    EtatDistribution,
    EtatEnvironnement,
    EtatFinance,
    EtatPortefeuille,
    LigneEngagement,
    RapportValidation,
    figer,
)
from ..monnaie import en_centimes, en_euros, multiplier, repartir
from ..registre import Registre
from . import m06_rd as m06
from . import m07_capacite as m07
from .contexte import Contexte, Sortie
from .m04_distribution import CANAUX_ETP, cout_mouvements, totaux_par_entreprise
from .m10_environnement import prix_calcul

# Ordre des coupes (M08 §4.4). « prorata » : au prorata entre lignes ;
# « dernier_dabord » : lignes entières, de la dernière saisie à la première.
ORDRE_COUPES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("media",), "prorata"),
    (("recherche_pub",), "prorata"),
    (("budget_app", "budget_direct"), "prorata"),
    (("initiative",), "dernier_dabord"),
    (("etude",), "dernier_dabord"),
    (("rd",), "prorata"),
    (("faisabilite",), "dernier_dabord"),
)
NON_COUPABLES = frozenset({"force_commerciale", "recrutement"})

COMPTE_PAR_CATEGORIE = {
    "media": gl.PUBLICITE_MEDIA,
    "recherche_pub": gl.RECHERCHE_PUB,
    "budget_app": gl.BUDGET_APP,
    "budget_direct": gl.BUDGET_DIRECT,
    "force_commerciale": gl.FORCE_COMMERCIALE,
    "initiative": gl.INITIATIVES,
    "recrutement": gl.RECRUTEMENT,
    "etude": gl.ETUDES,
    "rd": gl.RD,
    "faisabilite": gl.RD,
}


# ----------------------------------------------------------------------------------------
# Engagements
# ----------------------------------------------------------------------------------------
def _cout_indexe(euros: float, ipc: float) -> int:
    return multiplier(en_centimes(euros), ipc)


def _prix_etude(registre: Registre, type_etude: str, marche: str) -> float:
    prix = registre.valeur("m09.prix_etudes")
    p = prix[type_etude]
    return float(p[marche] if isinstance(p, Mapping) else p)


def calculer_engagements(
    formulaires: Mapping[str, Any],
    registre: Registre,
    ipc: float,
    effectifs_avant: Mapping[str, int],
) -> list[LigneEngagement]:
    """Lignes de dépenses couvertes par le budget, en centimes, dans un ordre déterministe.

    `effectifs_avant` : ETP de l'entreprise par canal à la fin de la période précédente.
    """
    lignes: list[LigneEngagement] = []
    cout_etp = registre.valeur("m04.cout_etp")
    for marque, mix in sorted(formulaires["mix"].items()):
        budget = en_centimes(mix["pub"]["budget"])
        recherche = multiplier(budget, mix["pub"]["part_recherche"])
        lignes.append(LigneEngagement("media", marque, marque, budget - recherche, 0))
        lignes.append(LigneEngagement("recherche_pub", marque, marque, recherche, 0))
    apres = {canal: 0 for canal in CANAUX_ETP}
    for marque, fc in sorted(formulaires["force_commerciale"].items()):
        cout = sum(fc[cle] * _cout_indexe(cout_etp[canal], ipc) for canal, cle in CANAUX_ETP.items())
        for canal, cle in CANAUX_ETP.items():
            apres[canal] += fc[cle]
        lignes.append(LigneEngagement("force_commerciale", marque, marque, cout, 0))
        lignes.append(LigneEngagement("budget_app", marque, marque, en_centimes(fc["budget_app"]), 0))
        lignes.append(LigneEngagement("budget_direct", marque, marque, en_centimes(fc["budget_direct"]), 0))
    recrutement = cout_mouvements(registre, effectifs_avant, apres, ipc)
    lignes.append(LigneEngagement("recrutement", "division", None, recrutement, 0))

    couts_initiatives = registre.valeur("m03.initiatives.couts")
    for i, ini in enumerate(formulaires["initiatives"]):
        c = couts_initiatives[ini["type"]]
        if "par_siege" in c:
            montant = multiplier(_cout_indexe(c["par_siege"], ipc), formulaires["mix"][ini["marque"]]["plan_capacite"])
        else:
            montant = _cout_indexe(c["fixe"], ipc)
        lignes.append(LigneEngagement("initiative", f"initiative:{i}", ini["marque"], montant, i))

    facteur_renforce = registre.valeur("m09.echantillon_renforce")["cout"]
    for i, et in enumerate(formulaires["etudes"]):
        montant = _cout_indexe(_prix_etude(registre, et["type"], et["marche"]), ipc)
        if et["renforce"]:
            montant = multiplier(montant, facteur_renforce)
        lignes.append(LigneEngagement("etude", f"etude:{i}", None, montant, i))

    cout_faisabilite = registre.valeur("m06.cout_faisabilite")
    for i, p in enumerate(formulaires["rd"]):
        lignes.append(LigneEngagement("rd", f"rd:{p['projet']}", None, en_centimes(p["budget"]), i))
        if p["faisabilite"]:
            lignes.append(LigneEngagement("faisabilite", f"faisabilite:{p['projet']}", None, _cout_indexe(cout_faisabilite, ipc), i))
    return lignes


# ----------------------------------------------------------------------------------------
# Coupes automatiques
# ----------------------------------------------------------------------------------------
def couper(lignes: Sequence[LigneEngagement], budget: int) -> tuple[list[LigneEngagement], list[dict[str, Any]], int]:
    """Applique les coupes de M08 §4.4.

    Renvoie (lignes après coupes, coupes effectuées, dépassement dû à la seule force commerciale).
    La force commerciale et les recrutements ne sont jamais coupés.
    """
    montants = [l.montant for l in lignes]
    total = sum(montants)
    excedent = total - budget
    coupes: list[dict[str, Any]] = []
    if excedent > 0:
        for categories, mode in ORDRE_COUPES:
            if excedent <= 0:
                break
            indices = [i for i, l in enumerate(lignes) if l.categorie in categories and montants[i] > 0]
            if not indices:
                continue
            if mode == "prorata":
                disponible = sum(montants[i] for i in indices)
                a_couper = min(excedent, disponible)
                parts = repartir(a_couper, [montants[i] for i in indices])
                for i, part in zip(indices, parts):
                    if part:
                        montants[i] -= part
                        coupes.append({"categorie": lignes[i].categorie, "ref": lignes[i].ref, "montant": part})
                excedent -= a_couper
            else:
                for i in sorted(indices, key=lambda j: lignes[j].ordre, reverse=True):
                    if excedent <= 0:
                        break
                    coupes.append({"categorie": lignes[i].categorie, "ref": lignes[i].ref, "montant": montants[i]})
                    excedent -= montants[i]
                    montants[i] = 0
    depassement = max(0, sum(m for l, m in zip(lignes, montants) if l.categorie in NON_COUPABLES) - budget)
    apres = [LigneEngagement(l.categorie, l.ref, l.marque, m, l.ordre) for l, m in zip(lignes, montants)]
    return apres, coupes, depassement


def appliquer_coupes_aux_formulaires(formulaires: Mapping[str, Any], lignes: Sequence[LigneEngagement]) -> dict[str, Any]:
    """Reporte les montants coupés dans les formulaires (en euros), pour l'affichage et la reconduction."""
    f = copy.deepcopy(dict(formulaires))
    par_ref = {(l.categorie, l.ref): l.montant for l in lignes}
    for marque, mix in f["mix"].items():
        media = par_ref[("media", marque)]
        recherche = par_ref[("recherche_pub", marque)]
        total = media + recherche
        mix["pub"]["budget"] = en_euros(total)
        if total:
            mix["pub"]["part_recherche"] = recherche / total
    for marque, fc in f["force_commerciale"].items():
        fc["budget_app"] = en_euros(par_ref[("budget_app", marque)])
        fc["budget_direct"] = en_euros(par_ref[("budget_direct", marque)])
    f["initiatives"] = [ini for i, ini in enumerate(f["initiatives"]) if par_ref[("initiative", f"initiative:{i}")] > 0]
    f["etudes"] = [et for i, et in enumerate(f["etudes"]) if par_ref[("etude", f"etude:{i}")] > 0]
    for p in f["rd"]:
        p["budget"] = en_euros(par_ref[("rd", f"rd:{p['projet']}")])
        if p["faisabilite"] and par_ref[("faisabilite", f"faisabilite:{p['projet']}")] == 0:
            p["faisabilite"] = False
    return f


# ----------------------------------------------------------------------------------------
# Étape 0 : contrôle des décisions
# ----------------------------------------------------------------------------------------
def _ecreter_prix(
    formulaires: dict[str, Any], precedent: Mapping[str, Any] | None, variation_max: float, exemptees: frozenset[str] = frozenset()
) -> list[dict[str, Any]]:
    """Variation de prix bornée à ±30 % ; pas de borne l'année d'une modification (M06 §4.6) ni d'un lancement."""
    ecretages = []
    if not precedent:
        return ecretages
    for marque, mix in formulaires["mix"].items():
        if marque in exemptees:
            continue
        ancien = precedent["mix"].get(marque, {}).get("prix") if marque in precedent["mix"] else None
        if ancien is None:
            continue
        bas, haut = ancien * (1 - variation_max), ancien * (1 + variation_max)
        if not bas <= mix["prix"] <= haut:
            nouveau = min(max(mix["prix"], bas), haut)
            ecretages.append({"marque": marque, "demande": mix["prix"], "applique": nouveau, "motif": "variation"})
            mix["prix"] = nouveau
    return ecretages


def prix_plancher(registre: Registre, marque: str, prec: Any, cout: float | None = None) -> float | None:
    """Prix conseillé minimal (anti-dumping, M04 §4.5) : pn_{b,c} ≥ coût unitaire estimé (M07 §4.5) dans
    tout canal où la marque est présente (couverture > 0 en t−1). `cout` : coût estimé imposé (marque
    lancée ou modifiée dans la période, sans historique de coût pour son projet)."""
    capacite = prec.sous_etats.get("capacite")
    distribution = prec.sous_etats.get("distribution")
    if cout is None:
        if capacite is None or marque not in capacite.cout_unitaire_estime:
            return None
        cout = capacite.cout_unitaire_estime[marque]
    canaux = registre.groupe("m04.canaux")
    couverture = distribution.couverture.get(marque, {}) if distribution is not None else {}
    presents = [c for c in canaux if couverture.get(c, 0.0) > 0] or ["direct"]
    facteur = min((1.0 - canaux[c]["remise"]) * (1.0 - canaux[c]["frais_marge"]) for c in presents)
    return cout / facteur


def cout_estime_nouveau_projet(registre: Registre, prec: Any, marche: str, projet: Any, cumul: float, plan: float) -> float:
    """Coût par siège sans historique (M07 §4.5) d'une marque lancée ou modifiée : intensité du projet
    sur la courbe d'expérience au cumul transféré, au prix du cloud réservé de la période."""
    env = prec.sous_etat("env")
    i = m07.intensite(registre, projet.intensite_base, cumul, plan)
    porteur = SimpleNamespace(marche=marche, attributs=projet.attributs)
    return m07.estimation_theorique(registre, porteur, i, env.prix_calcul_suivant["cloud"], env.ipc_suivant)


def _couts_sans_historique(registre: Registre, prec: Any, ops: Any, formulaires: Mapping[str, Any]) -> dict[str, float]:
    portefeuille = prec.sous_etat("portefeuille")
    capacite = prec.sous_etats.get("capacite")
    chi = float(registre.valeur("m07.transfert_experience"))
    couts = {}
    for b, ident in ops.modifiees.items():
        cumul = chi * (capacite.cumul.get(b, 0.0) if capacite is not None else 0.0)
        plan = float(formulaires["mix"][b]["plan_capacite"])
        couts[b] = cout_estime_nouveau_projet(registre, prec, ops.marques[b], portefeuille.projet(ident), cumul, plan)
    for l in ops.lancees:
        plan = float(formulaires["mix"][l["marque"]]["plan_capacite"])
        couts[l["marque"]] = cout_estime_nouveau_projet(registre, prec, l["marche"], portefeuille.projet(l["projet"]), 0.0, plan)
    return couts


def _anti_dumping(
    registre: Registre, formulaires: dict[str, Any], soumis: Mapping[str, Any] | None, prec: Any, couts: Mapping[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Un prix soumis sous le plancher est refusé ; un prix par défaut (ou écrêté) est relevé au plancher."""
    releves = []
    couts = couts or {}
    for marque, mix in sorted(formulaires["mix"].items()):
        plancher = prix_plancher(registre, marque, prec, couts.get(marque))
        if plancher is None or mix["prix"] >= plancher:
            continue
        demande = (soumis or {}).get("mix", {}).get(marque, {}).get("prix")
        if demande is not None and float(demande) < plancher:
            cout = couts.get(marque, prec.sous_etat("capacite").cout_unitaire_estime.get(marque, 0.0))
            raise ErreurDecision(
                f"mix.{marque}.prix",
                f"prix sous le coût de revient estimé : le prix net du canal le moins rémunérateur doit couvrir "
                f"{cout:.2f} € par siège (prix minimal {plancher:.2f} €)",
            )
        releves.append({"marque": marque, "demande": mix["prix"], "applique": plancher, "motif": "anti_dumping"})
        mix["prix"] = plancher
    return releves


def plafond_investissement(registre: Registre, chiffre_affaires_prec: int, ipc: float) -> int:
    """Kcap_t = max(K_min, θ_K · CA_{t−1}), en centimes (M07 §4.2)."""
    k_min = multiplier(en_centimes(registre.valeur("m07.plafond_invest_min")), ipc)
    return max(k_min, multiplier(chiffre_affaires_prec, registre.valeur("m07.plafond_invest_ratio")))


def _controler_investissement(registre: Registre, formulaires: Mapping[str, Any], periode: int, ca_prec: int, ipc: float) -> None:
    achat = formulaires["capacite"]["achat_parc_uc"]
    if achat <= 0:
        return
    montant = en_centimes(achat * prix_calcul(registre, periode)["parc"])
    plafond = plafond_investissement(registre, ca_prec, ipc)
    if montant > plafond:
        raise ErreurDecision(
            "capacite.achat_parc_uc",
            f"investissement de {en_euros(montant):,.0f} € au-delà du plafond autorisé par le groupe ({en_euros(plafond):,.0f} €)".replace(",", " "),
        )


def controler(ctx: Contexte) -> Sortie:
    registre = ctx.registre
    prec = ctx.precedent
    portefeuille: EtatPortefeuille = prec.sous_etat("portefeuille")
    distribution: EtatDistribution = prec.sous_etat("distribution")
    env: EtatEnvironnement = prec.sous_etat("env")
    finance: EtatFinance = prec.sous_etat("finance")
    ipc = env.ipc_suivant  # coûts de la période courante, publiés à la période précédente
    variation_max = registre.valeur("partie.max_variation_prix")

    en_cours = {p.id for p in portefeuille.projets if p.statut == m06.EN_COURS}
    noms_marques: set[str] = set()
    noms_projets: set[str] = set()
    appliquees, validations = {}, {}
    for entreprise in sorted(e.id for e in ctx.scenario.entreprises):
        marques = {m.id: m.marche for m in portefeuille.actives(entreprise)}
        precedent = prec.decisions_appliquees[entreprise].formulaires if entreprise in prec.decisions_appliquees else None
        soumis = (ctx.decisions_soumises or {}).get(entreprise)
        par_defaut = soumis is None
        brut = reconduction(precedent, en_cours) if par_defaut else soumis
        # Opérations de portefeuille d'abord : le mix porte sur les marques actives après opérations (M06 §4.6).
        actions = lire_portefeuille((brut or {}).get("portefeuille") or [])
        ops = m06.operations(registre, portefeuille, entreprise, actions, ctx.periode, noms_marques)
        formulaires = normaliser(brut, entreprise, ops.marques, registre)
        m06.controler_rd(registre, portefeuille, entreprise, formulaires["rd"], formulaires["estimations_immediates"], noms_projets)
        noms_marques |= {m06.normaliser_nom(l["nom"]) for l in ops.lancees}
        noms_projets |= {m06.normaliser_nom(p["nom"]) for p in formulaires["rd"] if p["nouveau"]}
        nouvelles = frozenset(ops.modifiees) | {l["marque"] for l in ops.lancees}
        ecretages = _ecreter_prix(formulaires, precedent, variation_max, nouvelles)
        ecretages += _anti_dumping(
            registre, formulaires, brut if not par_defaut else None, prec, _couts_sans_historique(registre, prec, ops, formulaires)
        )
        _controler_investissement(registre, formulaires, ctx.periode, finance.chiffre_affaires.get(entreprise, 0), env.ipc_suivant)
        avant = totaux_par_entreprise(distribution.effectifs, {entreprise: sorted(marques)})[entreprise]
        lignes = calculer_engagements(formulaires, registre, ipc, avant)
        budget = finance.budget_suivant[entreprise]
        lignes_apres, coupes, depassement = couper(lignes, budget)
        formulaires = appliquer_coupes_aux_formulaires(formulaires, lignes_apres)
        appliquees[entreprise] = DecisionsAppliquees(formulaires=figer(formulaires), engagements=tuple(lignes_apres))
        validations[entreprise] = RapportValidation(
            entreprise=entreprise,
            decisions_par_defaut=par_defaut,
            budget=budget,
            engagements_avant=sum(l.montant for l in lignes),
            engagements_apres=sum(l.montant for l in lignes_apres),
            ecretages=figer(ecretages),
            coupes=figer(coupes),
            depassement_force_commerciale=depassement,
        )
    return Sortie(decisions_appliquees=appliquees, validations=validations)


# ----------------------------------------------------------------------------------------
# Étape 11 : comptabilité et budget suivant
# ----------------------------------------------------------------------------------------
def budget_suivant(contribution_nette: int, registre: Registre, ipc_suivant: float) -> int:
    """B_{t+1} = clip(β_B · CN_t, B^min · IPC_{t+1}, B^max · IPC_{t+1}) (prêts : incrément E7)."""
    beta = registre.valeur("m08.part_budget")
    plancher = multiplier(en_centimes(registre.valeur("m08.budget_min")), ipc_suivant)
    plafond = multiplier(en_centimes(registre.valeur("m08.budget_max")), ipc_suivant)
    return min(max(multiplier(contribution_nette, beta), plancher), plafond)


def ecritures_chiffre_affaires(periode: int, entreprise: str, portefeuille: EtatPortefeuille, marche: Any, distribution: EtatDistribution) -> list[gl.Ecriture]:
    """CA_b = Σ_{s,c} Q_{b,s,c} · pn_{b,c} (M08 §4.2), une écriture par marque et par canal."""
    ecritures = []
    for m in portefeuille.actives(entreprise):
        ventes = marche.ventes.get(m.id, {})
        for canal, pn in sorted(distribution.prix_nets.get(m.id, {}).items()):
            sieges = sum(v.get(canal, 0.0) for _s, v in sorted(ventes.items()))
            e = gl.produit(periode, entreprise, en_centimes(sieges * pn), "M08", f"ventes {m.id} {canal}", m.id)
            if e is not None:
                ecritures.append(e)
    return ecritures


def ecritures_capacite(periode: int, entreprise: str, portefeuille: EtatPortefeuille, capacite: Any) -> list[gl.Ecriture]:
    """Coût de service par marque (M07 §4.3), capacité inutilisée du parc, investissement de la période."""
    ecritures: list[gl.Ecriture | None] = []
    for m in portefeuille.actives(entreprise):
        c = capacite.couts.get(m.id)
        if c is None:
            continue
        ecritures.append(gl.charge(periode, entreprise, gl.COUT_SERVICE, c["cloud"], "M07", f"cloud {m.id}", m.id))
        ecritures.append(gl.charge(periode, entreprise, gl.COUT_SERVICE, c["cloud_engagement"], "M07", f"cloud réservé non utilisé {m.id}", m.id))
        ecritures.append(gl.charge(periode, entreprise, gl.COUT_SERVICE, c["securite"], "M07", f"sécurité {m.id}", m.id))
        ecritures.append(gl.charge(periode, entreprise, gl.COUT_SERVICE, c["parc_autres"], "M07", f"parc (capital, exploitation) {m.id}", m.id))
        ecritures.append(gl.amortissement(periode, entreprise, gl.COUT_SERVICE, c["parc_amortissement"], "M07", f"parc (amortissement) {m.id}", m.id))
    inutile = capacite.inutilise.get(entreprise, {})
    ecritures.append(gl.charge(periode, entreprise, gl.CAPACITE_INUTILISEE, inutile.get("autres", 0), "M07", "parc inutilisé (capital, exploitation)"))
    ecritures.append(gl.amortissement(periode, entreprise, gl.CAPACITE_INUTILISEE, inutile.get("amortissement", 0), "M07", "parc inutilisé (amortissement)"))
    ecritures.append(gl.investissement(periode, entreprise, capacite.investissement.get(entreprise, 0), "M07", "achat de parc GPU"))
    return [e for e in ecritures if e is not None]


def ecritures_portefeuille(periode: int, entreprise: str, portefeuille: EtatPortefeuille) -> list[gl.Ecriture]:
    """Coût exceptionnel de retrait des marques retirées dans la période (M06 §4.6)."""
    ecritures = []
    for m in portefeuille.marques:
        if m.entreprise == entreprise and m.id in portefeuille.couts_retrait:
            e = gl.charge(periode, entreprise, gl.EXCEPTIONNELS, portefeuille.couts_retrait[m.id], "M06", f"retrait de {m.id}")
            if e is not None:
                ecritures.append(e)
    return ecritures


def comptabiliser(ctx: Contexte) -> Sortie:
    env: EtatEnvironnement = ctx.courant("env")
    portefeuille: EtatPortefeuille = ctx.courant("portefeuille")
    prec_fin: EtatFinance = ctx.precedent.sous_etat("finance")
    ecritures = []
    ca, cn, comptes, budgets_suivants = {}, {}, {}, {}
    marche = ctx.courant("marche")
    distribution = ctx.courant("distribution")
    capacite = ctx.courant("capacite")
    for entreprise, decisions in sorted(ctx.decisions.items()):
        propres = list(ecritures_chiffre_affaires(ctx.periode, entreprise, portefeuille, marche, distribution))
        propres += ecritures_capacite(ctx.periode, entreprise, portefeuille, capacite)
        propres += ecritures_portefeuille(ctx.periode, entreprise, portefeuille)
        for ligne in decisions.engagements:
            e = gl.charge(
                ctx.periode, entreprise, COMPTE_PAR_CATEGORIE[ligne.categorie], ligne.montant, "M08",
                f"{ligne.categorie} {ligne.ref}", ligne.marque if COMPTE_PAR_CATEGORIE[ligne.categorie] in gl.COMPTES_DE_MARQUE else None,
            )
            if e is not None:
                propres.append(e)
        gl.verifier_equilibre(propres)
        marques = [m.id for m in portefeuille.actives(entreprise)]
        cr = gl.compte_de_resultat(propres, entreprise, marques)
        comptes[entreprise] = cr
        ca[entreprise] = cr.division["chiffre_affaires"]
        cn[entreprise] = cr.division["contribution_nette"]
        budgets_suivants[entreprise] = budget_suivant(cn[entreprise], ctx.registre, env.ipc_suivant)
        ecritures.extend(propres)
    finance = EtatFinance(
        chiffre_affaires=figer(ca),
        contribution_nette=figer(cn),
        comptes=figer(comptes),
        budget_courant=figer(dict(prec_fin.budget_suivant)),
        budget_suivant=figer(budgets_suivants),
    )
    return Sortie(sous_etats={"finance": finance}, ecritures=tuple(ecritures))
