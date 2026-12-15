"""M06 — R&D (versions de modèle) et portefeuille de marques (`M06-rd-et-portefeuille.md`).

Trois temps :
- étape 0 (contrôle des décisions, M08a) : `operations` et `controler_rd` valident les opérations
  de portefeuille et les projets, et donnent les marques actives après opérations, sur lesquelles
  porte le reste du contrôle ;
- étape 3 (M06a) : opérations de portefeuille au début de la période (modifier, lancer, retirer),
  création des projets (I_min, I^0, BR figés), abandons, études de faisabilité, estimations immédiates ;
- étape 10 (M06b) : budgets de la période cumulés, achèvement en fin de période (§4.3) avec un tirage
  uniforme par (entreprise, projet, période), indexation du budget requis des projets inachevés.

Unités : budgets en centimes ; intensités en UC par siège-année.
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ..canonique import json_canonique
from ..erreurs import ErreurDecision, ErreurScenario
from ..etat import EtatPortefeuille, Marque, Projet, figer
from ..graines import Graines
from ..monnaie import en_centimes, multiplier
from ..registre import Registre
from ..scenario import CODE_MARCHE
from .communs import par_cle
from .contexte import Contexte, Sortie
from .m02_perceptions import f_k

LETTRE_MARCHE = {marche: code for code, marche in CODE_MARCHE.items()}
ACTIONS = ("maintenir", "modifier", "lancer", "retirer")
EN_COURS, ACHEVE, ABANDONNE = "en_cours", "acheve", "abandonne"


def id_projet(entreprise: str, marche: str, numero: int) -> str:
    return f"{entreprise}-P{LETTRE_MARCHE[marche]}-{numero:03d}"


def motif_projet(entreprise: str, marche: str) -> re.Pattern[str]:
    return re.compile(rf"^{entreprise}-P{LETTRE_MARCHE[marche]}-\d{{3}}$")


def id_marque(entreprise: str, marche: str, numero: int) -> str:
    return f"{entreprise}-{LETTRE_MARCHE[marche]}-{numero:02d}"


# ----------------------------------------------------------------------------------------
# §4.1 Intensité minimale
# ----------------------------------------------------------------------------------------
def niveaux(registre: Registre, marche: str, x: Mapping[str, float]) -> dict[str, float]:
    """u_k(x_k) ∈ [0, 1] : niveau normalisé de l'attribut, avec la forme f_k de M02 (log pour la mémoire)."""
    return {k: (f_k(registre, marche, k, x[k]) - 1.0) / 6.0 for k in registre.monde["marches"][marche]["attributs"]}


def _poids(registre: Registre, marche: str, cle: str) -> dict[str, float]:
    """Poids par attribut, à partir de sa catégorie d'intensité de calcul (0 si la catégorie n'est pas pondérée)."""
    par_categorie = registre.valeur(cle)
    return {
        k: float(par_categorie.get(d.get("intensite_calcul"), 0.0))
        for k, d in registre.monde["marches"][marche]["attributs"].items()
    }


def intensite_minimale(registre: Registre, marche: str, x: Mapping[str, float]) -> float:
    """I_min(x) = I^base_m · exp( Σ_k a_{m,k} · u_k(x_k) )."""
    base = float(par_cle(registre.valeur("m06.intensite_base"), marche, "m06.intensite_base"))
    a = _poids(registre, marche, "m06.coefficients_intensite")
    u = niveaux(registre, marche, x)
    return base * math.exp(sum(a[k] * u[k] for k in u))


def intensite_accordee(intensite_visee: float | None, intensite_min: float) -> float:
    """I^0 = max(I^req, I_min) ; « minimale » (None) donne I_min."""
    return intensite_min if intensite_visee is None else max(float(intensite_visee), intensite_min)


# ----------------------------------------------------------------------------------------
# §4.2 Budget nécessaire
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class FacteursBudget:
    complexite: float
    nouveaute: float
    pression: float
    experience: float
    intensite_min: float
    intensite_base: float


def facteurs_budget(
    registre: Registre,
    marche: str,
    x: Mapping[str, float],
    intensite_visee: float | None,
    acheves: Sequence[Mapping[str, float]],
) -> FacteursBudget:
    """Cx, Nv, Pr, Xp de §4.2 ; `acheves` : spécifications des projets achevés de l'entreprise sur le marché."""
    u = niveaux(registre, marche, x)
    b = _poids(registre, marche, "m06.complexite")
    cx = 1.0 + sum(b[k] * u[k] for k in u)
    nouveaute = registre.valeur("m06.cout_nouveaute")
    if acheves:
        nu = float(par_cle(nouveaute["nu"], marche, "m06.cout_nouveaute.nu"))
        distance = min(sum((u[k] - uj[k]) ** 2 for k in u) for uj in (niveaux(registre, marche, xj) for xj in acheves))
        nv = 1.0 + nu * distance
    else:
        nv = float(par_cle(nouveaute["premier"], marche, "m06.cout_nouveaute.premier"))
    i_min = intensite_minimale(registre, marche, x)
    i0 = intensite_accordee(intensite_visee, i_min)
    pr = 1.0 + float(registre.valeur("m06.pression_cout_kappa")) * (i_min / i0) ** float(registre.valeur("m06.pression_cout_eta"))
    xp = (1.0 + len(acheves)) ** (-float(registre.valeur("m06.experience_rd")))
    return FacteursBudget(cx, nv, pr, xp, i_min, i0)


def budget_requis(
    registre: Registre,
    marche: str,
    x: Mapping[str, float],
    intensite_visee: float | None,
    acheves: Sequence[Mapping[str, float]],
    ipc: float,
) -> int:
    """BR = B^base_m · Cx · Nv · Pr · Xp · IPC_t, en centimes (figé à la création du projet)."""
    f = facteurs_budget(registre, marche, x, intensite_visee, acheves)
    base = float(par_cle(registre.valeur("m06.budget_base"), marche, "m06.budget_base"))
    return en_centimes(base * f.complexite * f.nouveaute * f.pression * f.experience * ipc)


def specifications_achevees(portefeuille: EtatPortefeuille, entreprise: str, marche: str, avant: int | None = None) -> list[Mapping[str, float]]:
    """Spécifications des projets achevés de l'entreprise sur le marché (achevés avant la période `avant`)."""
    return [
        p.attributs
        for p in sorted(portefeuille.projets, key=lambda p: p.id)
        if p.entreprise == entreprise and p.marche == marche and p.statut == ACHEVE
        and (avant is None or (p.periode_achevement or 0) < avant)
    ]


# ----------------------------------------------------------------------------------------
# §4.3 Achèvement
# ----------------------------------------------------------------------------------------
def probabilite_achevement(cumul: int, requis: int, fenetre: float) -> float:
    """1 si B^cum ≥ BR ; (B^cum / BR − (1 − w)) / w dans la fenêtre ; 0 en dessous."""
    if cumul >= requis:
        return 1.0
    ratio = cumul / requis
    if ratio < 1.0 - fenetre:
        return 0.0
    return (ratio - (1.0 - fenetre)) / fenetre


def tirage(graines: Graines, periode: int, entreprise: str, projet: str) -> float:
    """Une valeur uniforme par (entreprise, projet, période), indépendante des autres modules."""
    return float(graines.generateur(periode, f"rd:{entreprise}:{projet}").random())


# ----------------------------------------------------------------------------------------
# §4.5 Estimation immédiate
# ----------------------------------------------------------------------------------------
def _empreinte_specification(marche: str, x: Mapping[str, float], intensite_visee: float | None) -> str:
    texte = json_canonique({"marche": marche, "x": dict(sorted(x.items())), "intensite_visee": intensite_visee})
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:16]


def estimation(
    registre: Registre,
    graines: Graines,
    periode: int,
    entreprise: str,
    marche: str,
    x: Mapping[str, float],
    intensite_visee: float | None,
    restant: int,
) -> int:
    """BR_restant · (1 + β_m · U_spec), U_spec ∈ [U_lo, 1] fixé par (graine, entreprise, spécification, période).

    Toujours au-dessus du budget restant : l'allouer garantit l'achèvement.
    """
    if restant <= 0:
        return 0
    beta = float(par_cle(registre.valeur("m06.biais_estimation"), marche, "m06.biais_estimation"))
    u_lo = float(registre.valeur("m06.u_lo"))
    flux = f"estimation:{entreprise}:{_empreinte_specification(marche, x, intensite_visee)}"
    u = u_lo + (1.0 - u_lo) * float(graines.generateur(periode, flux).random())
    return max(multiplier(restant, 1.0 + beta * u), restant + 1)


# ----------------------------------------------------------------------------------------
# Étape 0 : contrôle des opérations de portefeuille et de la R&D
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Operations:
    """Effet des opérations de portefeuille d'une entreprise (validées)."""

    marques: dict[str, str]  # marques actives après opérations : identifiant -> marché
    modifiees: dict[str, str]  # marque -> nouveau projet
    lancees: list[dict[str, str]]  # {marque, nom, marche, projet}, dans l'ordre des décisions
    retirees: list[str]


def normaliser_nom(nom: str) -> str:
    return " ".join(nom.split()).casefold()


def noms_de_marques(portefeuille: EtatPortefeuille) -> set[str]:
    return {normaliser_nom(m.nom) for m in portefeuille.marques}


def operations(
    registre: Registre,
    portefeuille: EtatPortefeuille,
    entreprise: str,
    actions: Sequence[Mapping[str, Any]],
    periode: int,
    noms_pris: Iterable[str] = (),
) -> Operations:
    """Valide les opérations (§4.6) et renvoie les marques actives qui en résultent.

    `actions` : formulaire `portefeuille` normalisé. `noms_pris` : noms (normalisés) déjà retenus
    par d'autres entreprises pendant la même période. Une marque absente des actions est maintenue.
    """
    actives = {m.id: m for m in portefeuille.actives(entreprise)}
    marques = {b: m.marche for b, m in actives.items()}
    modifiees: dict[str, str] = {}
    lancees: list[dict[str, str]] = []
    retirees: list[str] = []
    vues: set[str] = set()
    noms = noms_de_marques(portefeuille) | set(noms_pris)
    numeros: dict[str, int] = {}
    for m in portefeuille.marques:
        if m.entreprise == entreprise:
            numeros[m.marche] = max(numeros.get(m.marche, 0), int(m.id.rsplit("-", 1)[1]))
    max_marques = int(registre.valeur("partie.max_marques_par_marche"))

    def projet_utilisable(chemin: str, ident: Any, marche: str) -> Projet:
        p = portefeuille.projet(ident) if isinstance(ident, str) else None
        if p is None or p.entreprise != entreprise:
            raise ErreurDecision(f"{chemin}.projet", f"projet inconnu pour {entreprise} : {ident!r}")
        if p.statut != ACHEVE or (p.periode_achevement or 0) >= periode:
            raise ErreurDecision(f"{chemin}.projet", f"le projet {ident} n'est pas achevé")
        if p.marche != marche:
            raise ErreurDecision(f"{chemin}.projet", f"le projet {ident} concerne le marché {p.marche}, pas {marche}")
        return p

    for i, a in enumerate(actions):
        chemin = f"portefeuille[{i}]"
        action = a["action"]
        if action == "lancer":
            marche = a.get("marche")
            if marche not in registre.monde["marches"]:
                raise ErreurDecision(f"{chemin}.marche", f"marché inconnu : {marche!r}")
            projet_utilisable(chemin, a.get("projet"), marche)
            nom = str(a.get("nom") or "").strip()
            if not nom:
                raise ErreurDecision(f"{chemin}.nom", "nom de marque obligatoire")
            if normaliser_nom(nom) in noms:
                raise ErreurDecision(f"{chemin}.nom", f"le nom « {nom} » est déjà utilisé : un nom de marque ne se réutilise jamais")
            noms.add(normaliser_nom(nom))
            numeros[marche] = numeros.get(marche, 0) + 1
            ident = id_marque(entreprise, marche, numeros[marche])
            if a.get("marque") not in (None, ident):
                raise ErreurDecision(f"{chemin}.marque", f"la nouvelle marque reçoit l'identifiant {ident}")
            marques[ident] = marche
            lancees.append({"marque": ident, "nom": nom, "marche": marche, "projet": a["projet"]})
            continue
        b = a.get("marque")
        if b not in actives:
            raise ErreurDecision(f"{chemin}.marque", f"marque inconnue ou retirée pour {entreprise} : {b!r}")
        if b in vues:
            raise ErreurDecision(f"{chemin}.marque", "une seule opération par marque et par période")
        vues.add(b)
        if action == "modifier":
            p = projet_utilisable(chemin, a.get("projet"), actives[b].marche)
            if p.id == actives[b].projet:
                raise ErreurDecision(f"{chemin}.projet", f"{p.id} est déjà le projet de la marque {b}")
            modifiees[b] = p.id
        elif action == "retirer":
            retirees.append(b)
            del marques[b]
    for marche in sorted(set(marques.values())):
        n = sum(1 for m in marques.values() if m == marche)
        if n > max_marques:
            raise ErreurDecision("portefeuille", f"au plus {max_marques} marques par marché ({n} sur {marche})")
    return Operations(marques=marques, modifiees=modifiees, lancees=lancees, retirees=retirees)


def controler_rd(
    registre: Registre,
    portefeuille: EtatPortefeuille,
    entreprise: str,
    rd: Sequence[Mapping[str, Any]],
    estimations: Sequence[str],
    noms_pris: Iterable[str] = (),
) -> None:
    """Contrôle des projets (§3.1) : identifiants, unicité des noms, spécifications, limites."""
    noms = {normaliser_nom(p.nom) for p in portefeuille.projets} | set(noms_pris)
    actifs: dict[str, int] = {}
    connus: dict[str, str] = {}
    for i, p in enumerate(rd):
        chemin = f"rd[{i}]"
        ident = p["projet"]
        if p["nouveau"]:
            marche = p["marche"]
            if not motif_projet(entreprise, marche).match(ident):
                raise ErreurDecision(f"{chemin}.projet", f"identifiant attendu de la forme {id_projet(entreprise, marche, 1)}")
            if portefeuille.projet(ident) is not None:
                raise ErreurDecision(f"{chemin}.projet", f"l'identifiant {ident} est déjà utilisé")
            if normaliser_nom(p["nom"]) in noms:
                raise ErreurDecision(f"{chemin}.nom", f"le nom « {p['nom']} » est déjà utilisé : un nom de projet ne se réutilise jamais")
            noms.add(normaliser_nom(p["nom"]))
        else:
            existant = portefeuille.projet(ident)
            if existant is None or existant.entreprise != entreprise:
                raise ErreurDecision(f"{chemin}.projet", f"projet inconnu pour {entreprise} : {ident}")
            if existant.statut != EN_COURS:
                etat = "achevé" if existant.statut == ACHEVE else "abandonné"
                raise ErreurDecision(f"{chemin}.projet", f"le projet {ident} est {etat}")
            marche = existant.marche
        connus[ident] = marche
        if p["abandon"]:
            continue
        actifs[marche] = actifs.get(marche, 0) + 1
    maximum = int(registre.valeur("m06.max_projets_actifs"))
    for marche, n in sorted(actifs.items()):
        if n > maximum:
            raise ErreurDecision("rd", f"au plus {maximum} projets actifs par marché et par période ({n} sur {marche})")
    for i, ident in enumerate(estimations):
        if ident not in connus:
            existant = portefeuille.projet(ident)
            if existant is None or existant.entreprise != entreprise or existant.statut != EN_COURS:
                raise ErreurDecision(f"estimations_immediates[{i}]", f"projet inconnu ou terminé : {ident!r}")


# ----------------------------------------------------------------------------------------
# Étape 3 (M06a) : opérations de portefeuille et création des projets
# ----------------------------------------------------------------------------------------
def _projet_nouveau(registre: Registre, portefeuille: EtatPortefeuille, entreprise: str, p: Mapping[str, Any], periode: int, ipc: float) -> Projet:
    marche = p["marche"]
    x = {k: float(v) for k, v in sorted(p["x"].items())}
    acheves = specifications_achevees(portefeuille, entreprise, marche)
    f = facteurs_budget(registre, marche, x, p["intensite_visee"], acheves)
    return Projet(
        id=p["projet"], entreprise=entreprise, marche=marche, nom=p["nom"], attributs=figer(x),
        intensite_visee=p["intensite_visee"], intensite_min=f.intensite_min, intensite_base=f.intensite_base,
        budget_requis=budget_requis(registre, marche, x, p["intensite_visee"], acheves, ipc),
        depense=0, statut=EN_COURS, periode_creation=periode,
    )


def appliquer(
    registre: Registre,
    graines: Graines,
    periode: int,
    prec: EtatPortefeuille,
    formulaires: Mapping[str, Mapping[str, Any]],
    ipc: float,
    chiffre_affaires_prec: Mapping[str, int],
) -> EtatPortefeuille:
    """Opérations de portefeuille de toutes les entreprises, nouveaux projets, faisabilités, estimations.

    `chiffre_affaires_prec` : CA de la période précédente par marque (centimes), base du coût de retrait.
    """
    marques = {m.id: m for m in prec.marques}
    projets = {p.id: p for p in prec.projets}
    couts_retrait, faisabilites, estimations = {}, {}, {}
    taux_retrait = float(registre.valeur("m06.cout_retrait"))
    noms_pris: set[str] = set()
    for entreprise, d in sorted(formulaires.items()):
        ops = operations(registre, prec, entreprise, d.get("portefeuille", ()), periode, noms_pris)
        noms_pris |= {normaliser_nom(l["nom"]) for l in ops.lancees}
        for b, ident in sorted(ops.modifiees.items()):
            p = projets[ident]
            marques[b] = dataclasses.replace(
                marques[b], attributs=p.attributs, intensite_base=p.intensite_base, projet=p.id, periode_modification=periode,
            )
        for l in ops.lancees:
            p = projets[l["projet"]]
            marques[l["marque"]] = Marque(
                id=l["marque"], entreprise=entreprise, marche=l["marche"], nom=l["nom"], periode_lancement=periode,
                statut="active", attributs=p.attributs, intensite_base=p.intensite_base, projet=p.id,
            )
        for b in ops.retirees:
            marques[b] = dataclasses.replace(marques[b], statut="retiree", periode_retrait=periode)
            couts_retrait[b] = multiplier(int(chiffre_affaires_prec.get(b, 0)), taux_retrait)
        # projets : création, abandon, étude de faisabilité
        for p in d.get("rd", ()):
            ident = p["projet"]
            if p["nouveau"]:
                projets[ident] = _projet_nouveau(registre, prec, entreprise, p, periode, ipc)
            if p["abandon"]:
                projets[ident] = dataclasses.replace(projets[ident], statut=ABANDONNE)
                continue
            if p["faisabilite"]:
                q = projets[ident]
                faisabilites[ident] = {
                    "periode": periode,
                    "intensite_min": q.intensite_min,
                    "intensite_base": q.intensite_base,
                    "budget_requis": q.budget_requis,
                    "budget_restant": max(0, q.budget_requis - q.depense),
                }
        # estimations immédiates (budget restant avant les budgets de la période)
        par_projet = {}
        for ident in d.get("estimations_immediates", ()):
            q = projets[ident]
            par_projet[ident] = estimation(
                registre, graines, periode, entreprise, q.marche, q.attributs, q.intensite_visee, max(0, q.budget_requis - q.depense)
            )
        if par_projet:
            estimations[entreprise] = par_projet
    return EtatPortefeuille(
        marques=tuple(marques[b] for b in sorted(marques)),
        projets=tuple(projets[i] for i in sorted(projets)),
        faisabilites=figer(faisabilites),
        estimations=figer(estimations),
        achevements=figer({}),
        couts_retrait=figer(couts_retrait),
    )


def chiffre_affaires_par_marque(finance: Any) -> dict[str, int]:
    return {b: int(c["chiffre_affaires"]) for cr in finance.comptes.values() for b, c in cr.par_marque.items()}


def statut_conformite(marques: Iterable[Marque], evenements: Sequence[Mapping[str, Any]]) -> dict[str, tuple[str, ...]]:
    """§4.7 : pour chaque réglementation annoncée (M10), marques actives de son marché sous le seuil."""
    sortie = {}
    for e in evenements:
        if e["code"] != "EV-REG":
            continue
        sortie[e["id"]] = tuple(sorted(
            m.id for m in marques
            if m.statut == "active" and m.marche == e["marche"] and float(m.attributs[e["attribut"]]) < float(e["seuil"])
        ))
    return sortie


def executer_portefeuille(ctx: Contexte) -> Sortie:
    env = ctx.courant("env")
    formulaires = {f: d.formulaires for f, d in ctx.decisions.items()}
    etat = appliquer(
        ctx.registre, ctx.graines, ctx.periode, ctx.precedent.sous_etat("portefeuille"), formulaires, env.ipc,
        chiffre_affaires_par_marque(ctx.precedent.sous_etat("finance")),
    )
    etat = dataclasses.replace(etat, non_conformes=figer(statut_conformite(etat.marques, env.evenements)))
    return Sortie(sous_etats={"portefeuille": etat})


# ----------------------------------------------------------------------------------------
# Étape 10 (M06b) : achèvement
# ----------------------------------------------------------------------------------------
def achever(
    registre: Registre,
    graines: Graines,
    periode: int,
    portefeuille: EtatPortefeuille,
    budgets: Mapping[str, Mapping[str, int]],
    ipc: float,
    ipc_suivant: float,
) -> EtatPortefeuille:
    """Cumule les budgets de la période et évalue l'achèvement (§4.3).

    `budgets` : entreprise -> projet -> budget de la période (centimes, après coupes). Seuls les projets
    qui reçoivent un budget sont évalués. Le budget requis d'un projet resté inachevé est indexé
    sur l'indice des prix de la période suivante.
    """
    w = float(registre.valeur("m06.fenetre_incertitude"))
    projets, achevements = [], {}
    for p in portefeuille.projets:
        if p.statut != EN_COURS:
            projets.append(p)
            continue
        budget = int(budgets.get(p.entreprise, {}).get(p.id, 0))
        if budget > 0:
            p = dataclasses.replace(p, depense=p.depense + budget)
            prob = probabilite_achevement(p.depense, p.budget_requis, w)
            u = tirage(graines, periode, p.entreprise, p.id) if 0.0 < prob < 1.0 else None
            acheve = prob >= 1.0 or (u is not None and u < prob)
            achevements[p.id] = {"probabilite": prob, "tirage": u, "acheve": acheve}
            if acheve:
                projets.append(dataclasses.replace(p, statut=ACHEVE, periode_achevement=periode))
                continue
        projets.append(dataclasses.replace(p, budget_requis=multiplier(p.budget_requis, ipc_suivant / ipc)))
    return dataclasses.replace(portefeuille, projets=tuple(projets), achevements=figer(achevements))


def executer_achevement(ctx: Contexte) -> Sortie:
    env = ctx.courant("env")
    budgets = {
        f: {p["projet"]: en_centimes(p["budget"]) for p in d.formulaires.get("rd", ()) if not p["abandon"]}
        for f, d in ctx.decisions.items()
    }
    etat = achever(ctx.registre, ctx.graines, ctx.periode, ctx.courant("portefeuille"), budgets, env.ipc, env.ipc_suivant)
    return Sortie(sous_etats={"portefeuille": etat})


# ----------------------------------------------------------------------------------------
# Période 0 : projets de base des marques initiales
# ----------------------------------------------------------------------------------------
def projets_initiaux(registre: Registre, marques_initiales: Sequence[Any]) -> tuple[list[Projet], dict[str, str]]:
    """Un projet achevé par marque initiale (spécification et I^0 du scénario). Renvoie (projets, marque -> projet)."""
    projets, base, numeros = [], {}, {}
    for m in sorted(marques_initiales, key=lambda m: m.id):
        numeros[(m.entreprise, m.marche)] = numeros.get((m.entreprise, m.marche), 0) + 1
        ident = id_projet(m.entreprise, m.marche, numeros[(m.entreprise, m.marche)])
        i_min = intensite_minimale(registre, m.marche, m.attributs)
        if m.intensite_base < i_min * (1.0 - 1e-9):
            raise ErreurScenario(
                f"marques.{m.id}.intensite_base : {m.intensite_base:g} est sous l'intensité minimale de ses attributs ({i_min:.1f})"
            )
        projets.append(Projet(
            id=ident, entreprise=m.entreprise, marche=m.marche, nom=m.nom, attributs=figer(dict(m.attributs)),
            intensite_visee=float(m.intensite_base), intensite_min=i_min, intensite_base=float(m.intensite_base),
            budget_requis=0, depense=0, statut=ACHEVE, periode_creation=0, periode_achevement=0,
        ))
        base[m.id] = ident
    return projets, base
