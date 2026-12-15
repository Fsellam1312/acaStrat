"""M04 — Distribution et force commerciale (`M04-distribution-et-force-commerciale.md`).

- §4.1 effectif total, mouvements (recrutements, départs) et productivité des recrues ;
- §4.2 couverture des canaux Grands comptes et Intégrateurs, visibilité en magasins
  d'applications : stock qui se construit sous une pression de conquête Ω (ETP, publicité,
  dynamique de ventes, budget de mise en avant, programme partenaires) et s'érode par
  attrition, accélérée sans ETP, par compression de la marge du partenaire et par conflit
  de canal ;
- §4.3 canal Direct : couverture 1 ;
- §4.4 prix nets par canal pn = p (1 − δ_c)(1 − m_c).
Aucun aléa. La règle anti-dumping (§4.5) attend le coût de service (incrément E5).
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Any

from ..etat import EtatDistribution, EtatPortefeuille, figer
from ..monnaie import en_centimes, multiplier
from ..registre import Registre
from .communs import marche_du_segment, par_cle
from .contexte import Contexte, Sortie
from .m10_environnement import multiplicateur_cout

CANAUX_ETP = {"grands_comptes": "etp_grands_comptes", "integrateurs": "etp_integrateurs"}
DIRECT, APP = "direct", "app"
CANAUX_A_COUVERTURE = ("app", "grands_comptes", "integrateurs")


# ----------------------------------------------------------------------------------------
# §4.1 Effectifs
# ----------------------------------------------------------------------------------------
def effectifs_depuis_decisions(formulaires_par_entreprise: Mapping[str, Mapping]) -> dict[str, dict[str, int]]:
    effectifs = {}
    for _f, formulaires in sorted(formulaires_par_entreprise.items()):
        for marque, fc in sorted(formulaires["force_commerciale"].items()):
            effectifs[marque] = {canal: int(fc[cle]) for canal, cle in CANAUX_ETP.items()}
    return effectifs


def totaux_par_entreprise(effectifs: Mapping[str, Mapping[str, int]], marques_par_entreprise: Mapping[str, list[str]]) -> dict[str, dict[str, int]]:
    """Effectif de chaque entreprise par canal."""
    return {
        f: {canal: sum(effectifs.get(m, {}).get(canal, 0) for m in marques) for canal in CANAUX_ETP}
        for f, marques in sorted(marques_par_entreprise.items())
    }


def mouvements(avant: Mapping[str, int], apres: Mapping[str, int]) -> dict[str, int]:
    """Recrues et départs sur l'effectif TOTAL : la réallocation entre marques et canaux est gratuite."""
    delta = sum(apres.values()) - sum(avant.values())
    return {"recrues": max(0, delta), "departs": max(0, -delta)}


def _cout_moyen(registre: Registre, composition: Mapping[str, int], ipc: float) -> int:
    """Coût annuel moyen d'un ETP de l'effectif `composition`, en centimes."""
    cout_etp = registre.valeur("m04.cout_etp")
    total = sum(composition.values())
    if total == 0:
        return 0
    return round(sum(n * multiplier(en_centimes(cout_etp[c]), ipc) for c, n in composition.items()) / total)


def cout_mouvements(registre: Registre, avant: Mapping[str, int], apres: Mapping[str, int], ipc: float) -> int:
    """h · c̄^FTE · recrues + l · c̄^FTE · départs (centimes). c̄ : coût moyen de l'effectif d'arrivée
    pour les recrues, de l'effectif de départ pour les départs."""
    m = mouvements(avant, apres)
    cout = 0
    if m["recrues"]:
        cout += multiplier(m["recrues"] * _cout_moyen(registre, apres, ipc), registre.valeur("m04.cout_recrutement"))
    if m["departs"]:
        cout += multiplier(m["departs"] * _cout_moyen(registre, avant, ipc), registre.valeur("m04.cout_licenciement"))
    return cout


def productivite(registre: Registre, avant: Mapping[str, int], apres: Mapping[str, int]) -> float:
    """ψ = 1 − (1 − ψ_new) · max(0, ΔF) / F^tot."""
    total = sum(apres.values())
    if total == 0:
        return 1.0
    return 1.0 - (1.0 - registre.valeur("m04.productivite_recrue")) * mouvements(avant, apres)["recrues"] / total


# ----------------------------------------------------------------------------------------
# §4.4 Prix nets et marge des partenaires
# ----------------------------------------------------------------------------------------
def prix_nets(registre: Registre, formulaires_par_entreprise: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, float]]:
    canaux = registre.groupe("m04.canaux")
    return {
        b: {c: mix["prix"] * (1.0 - d["remise"]) * (1.0 - d["frais_marge"]) for c, d in sorted(canaux.items())}
        for _f, formulaires in sorted(formulaires_par_entreprise.items())
        for b, mix in sorted(formulaires["mix"].items())
    }


def marge_partenaire(registre: Registre, canal: str, prix: float) -> float:
    """mabs = p (1 − δ_c) m_c : marge absolue du partenaire par siège."""
    d = registre.groupe("m04.canaux")[canal]
    return prix * (1.0 - d["remise"]) * d["frais_marge"]


# ----------------------------------------------------------------------------------------
# §4.2 Couverture
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class EntreeCouverture:
    """Ce qui pousse ou érode la couverture d'une marque dans les trois canaux à couverture."""

    etp_effectifs: Mapping[str, float]  # F^eff_{b,c} (GC, INT)
    etp: Mapping[str, int]  # F_{b,c} décidés
    pression_pub: float  # G_{b,t} (M03)
    pull: Mapping[str, float]  # part de la marque dans les ventes du canal, t−1
    budget_app: float  # Bd^app (€)
    cpe_digital: float  # € / 1 000 expositions
    habitants: float  # population du marché
    partenaires: float  # Ini^part (pression additionnelle INT)
    marge_avant: Mapping[str, float]  # mabs_{t−1} par canal
    marge: Mapping[str, float]  # mabs_t par canal
    part_direct_b2b: float  # s^DIR_{b,B2B,t−1}


def _reponse(registre: Registre) -> dict[str, Any]:
    return dict(registre.valeur("m04.reponse_couverture"))


def pression_conquete(registre: Registre, canal: str, e: EntreeCouverture) -> float:
    """Ω_{b,c} (§4.2)."""
    r = _reponse(registre)
    pull = r["beta_pull"] * e.pull.get(canal, 0.0)
    if canal == APP:
        return r["beta_app"] * e.budget_app * 1000.0 / (e.cpe_digital * e.habitants) + pull
    n_ref = registre.groupe("m04.canaux")[canal]["entites"]
    omega = par_cle(r["beta_etp"], canal, "m04.reponse_couverture.beta_etp") * e.etp_effectifs.get(canal, 0.0) / n_ref
    omega += par_cle(r["beta_pub"], canal, "m04.reponse_couverture.beta_pub") * e.pression_pub
    if canal == "integrateurs":
        omega += pull + e.partenaires
    return omega


def facteur_attrition(registre: Registre, canal: str, e: EntreeCouverture) -> float:
    """Z_{b,c} ≥ 1 (§4.2)."""
    z = 1.0
    if canal in CANAUX_ETP and e.etp.get(canal, 0) == 0:
        z += registre.valeur("m04.acceleration_sans_etp")
    avant, apres = e.marge_avant.get(canal, 0.0), e.marge.get(canal, 0.0)
    if avant > 0 and apres < avant:
        z += registre.valeur("m04.acceleration_marge") * (avant - apres) / avant
    if canal == "integrateurs":
        depassement = e.part_direct_b2b - registre.valeur("m04.seuil_conflit_direct")
        if depassement > 0:
            z += registre.valeur("m04.acceleration_conflit") * depassement
    return z


def _taux_attrition(registre: Registre, canal: str, z: float) -> float:
    return min(1.0, float(registre.valeur("m04.attrition")[canal]) * z)


def couverture_suivante(registre: Registre, canal: str, precedente: float, e: EntreeCouverture) -> float:
    """cov_t = c̃ + (cov^max − c̃)(1 − exp(−Ω)), avec c̃ = cov_{t−1}(1 − δ^att Z)."""
    cmax = registre.groupe("m04.canaux")[canal]["couverture_max"]
    c_tilde = precedente * (1.0 - _taux_attrition(registre, canal, facteur_attrition(registre, canal, e)))
    return c_tilde + (cmax - c_tilde) * (1.0 - math.exp(-pression_conquete(registre, canal, e)))


def couverture_stationnaire(registre: Registre, canal: str, e: EntreeCouverture) -> float:
    """Point fixe de `couverture_suivante` : cov* = cov^max · x / (a + x − a·x), x = 1 − exp(−Ω), a = δ^att Z."""
    cmax = registre.groupe("m04.canaux")[canal]["couverture_max"]
    x = 1.0 - math.exp(-pression_conquete(registre, canal, e))
    a = _taux_attrition(registre, canal, facteur_attrition(registre, canal, e))
    return cmax * x / (a + x - a * x) if x > 0 else 0.0


# ----------------------------------------------------------------------------------------
# Dynamique de ventes et conflit de canal (t−1)
# ----------------------------------------------------------------------------------------
def parts_de_canal(marche_prec: Any, marques_par_marche: Mapping[str, Sequence[str]]) -> dict[str, dict[str, float]]:
    """Pull_{b,c} : part de la marque dans les ventes du canal, sur son marché, en t−1."""
    if marche_prec is None:
        return {}
    sortie: dict[str, dict[str, float]] = {}
    for _m, marques in sorted(marques_par_marche.items()):
        par_canal = {b: {} for b in marques}
        for b in marques:
            for canaux in marche_prec.ventes.get(b, {}).values():
                for c, q in canaux.items():
                    par_canal[b][c] = par_canal[b].get(c, 0.0) + q
        totaux: dict[str, float] = {}
        for v in par_canal.values():
            for c, q in v.items():
                totaux[c] = totaux.get(c, 0.0) + q
        for b in marques:
            sortie[b] = {c: q / totaux[c] for c, q in par_canal[b].items() if totaux.get(c, 0.0) > 0}
    return sortie


def parts_direct_b2b(registre: Registre, marche_prec: Any) -> dict[str, float]:
    """s^DIR_{b,B2B} : part des ventes B2B de la marque réalisée en direct, en t−1."""
    if marche_prec is None:
        return {}
    b2b = set(registre.valeur("m04.segments_b2b"))
    sortie = {}
    for b, segments in marche_prec.ventes.items():
        total = sum(q for s, canaux in segments.items() if s in b2b for q in canaux.values())
        direct = sum(canaux.get(DIRECT, 0.0) for s, canaux in segments.items() if s in b2b)
        sortie[b] = direct / total if total > 0 else 0.0
    return sortie


# ----------------------------------------------------------------------------------------
# Calcul de la période
# ----------------------------------------------------------------------------------------
def calculer(
    registre: Registre,
    formulaires: Mapping[str, Mapping[str, Any]],
    portefeuille: EtatPortefeuille,
    population: Mapping[str, float],
    pression_pub: Mapping[str, float],
    cpe_digital: Mapping[str, float],
    prec: EtatDistribution | None,
    prix_avant: Mapping[str, float],
    marche_prec: Any,
) -> EtatDistribution:
    """Une période. Sans `prec` (période 0) : couverture stationnaire, dynamique de ventes répartie
    également entre les marques du marché, ni conflit ni compression de marge."""
    effectifs = effectifs_depuis_decisions(formulaires)
    marques_entreprise = {f: sorted(d["force_commerciale"]) for f, d in formulaires.items()}
    apres = totaux_par_entreprise(effectifs, marques_entreprise)
    avant = totaux_par_entreprise(prec.effectifs, marques_entreprise) if prec is not None else apres
    psi = {f: productivite(registre, avant[f], apres[f]) for f in sorted(formulaires)}
    mouv = {f: mouvements(avant[f], apres[f]) for f in sorted(formulaires)} if prec is not None else {}

    marches = {m.id: m.marche for m in portefeuille.actives()}
    par_marche: dict[str, list[str]] = {}
    for b, m in sorted(marches.items()):
        par_marche.setdefault(m, []).append(b)
    habitants = {
        m: sum(v for s, v in population.items() if marche_du_segment(registre, s) == m) for m in par_marche
    }
    if prec is None:
        pull = {b: {c: 1.0 / len(par_marche[m]) for c in CANAUX_A_COUVERTURE} for b, m in marches.items()}
        direct_b2b: dict[str, float] = {}
    else:
        pull = parts_de_canal(marche_prec, par_marche)
        direct_b2b = parts_direct_b2b(registre, marche_prec)
    valeur_partenaires = registre.valeur("m03.initiatives.partenaires", None)
    cov0_app = registre.valeur("m04.visibilite_initiale_app")

    couverture = {}
    for f, d in sorted(formulaires.items()):
        partenaires = {i["marque"] for i in d["initiatives"] if i["type"] == "partenaires"}
        for b, mix in sorted(d["mix"].items()):
            fc = d["force_commerciale"][b]
            prix = mix["prix"]
            ancien = prix_avant.get(b, prix)
            e = EntreeCouverture(
                etp_effectifs={c: psi[f] * effectifs[b][c] for c in CANAUX_ETP},
                etp=effectifs[b],
                pression_pub=float(pression_pub.get(b, 0.0)),
                pull=pull.get(b, {}),
                budget_app=float(fc["budget_app"]),
                cpe_digital=float(cpe_digital[marches[b]]),
                habitants=habitants[marches[b]],
                partenaires=float(valeur_partenaires) if b in partenaires else 0.0,
                marge_avant={c: marge_partenaire(registre, c, ancien) for c in CANAUX_A_COUVERTURE},
                marge={c: marge_partenaire(registre, c, prix) for c in CANAUX_A_COUVERTURE},
                part_direct_b2b=direct_b2b.get(b, 0.0),
            )
            cov = {DIRECT: 1.0}
            for c in CANAUX_A_COUVERTURE:
                if prec is None:
                    cov[c] = couverture_stationnaire(registre, c, e)
                else:
                    depart = prec.couverture.get(b, {}).get(c, cov0_app if c == APP else 0.0)
                    cov[c] = couverture_suivante(registre, c, depart, e)
            couverture[b] = cov
    return EtatDistribution(
        effectifs=figer(effectifs),
        mouvements=figer(mouv),
        productivite=figer(psi),
        couverture=figer(couverture),
        prix_nets=figer(prix_nets(registre, formulaires)),
    )


def couts_digitaux(registre: Registre, com: Any, marches: Sequence[str], ipc: float) -> dict[str, float]:
    """cpe du digital payant par marché (congestion sur la dépense de l'industrie en t−1, M03 §4.1)."""
    from .m03_communication import DIGITAL, couts_par_mille

    return {m: couts_par_mille(registre, m, ipc, com.depense_digitale.get(m, 0.0) if com else 0.0)[DIGITAL] for m in marches}


def executer(ctx: Contexte) -> Sortie:
    registre = ctx.registre
    prec = ctx.precedent
    formulaires = {f: d.formulaires for f, d in ctx.decisions.items()}
    prix_avant = {
        b: mix["prix"] for _f, d in sorted(prec.decisions_appliquees.items()) for b, mix in d.formulaires["mix"].items()
    }
    portefeuille = ctx.courant("portefeuille")
    etat = calculer(
        registre,
        formulaires,
        portefeuille,
        ctx.courant("demande").population,
        ctx.courant("communication").pression,
        couts_digitaux(registre, prec.sous_etats.get("communication"), sorted(registre.monde["marches"]),
                       ctx.courant("env").ipc * multiplicateur_cout(ctx.courant("env").evenements, "medias", ctx.periode)),
        prec.sous_etat("distribution"),
        prix_avant,
        prec.sous_etats.get("marche"),
    )
    return Sortie(sous_etats={"distribution": etat})

