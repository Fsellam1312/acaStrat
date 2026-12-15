"""M01 — Population et modèle de choix (`06-specification-mathematique/M01-population-et-choix.md`).

Le cœur est fait de fonctions pures sur des tableaux NumPy :
- `archetypes` : paramètres individuels (§4.1) ;
- `probabilites` : utilités (§4.2–4.4), considération et logit par canal (§4.5) ;
- `rationner` : contrainte de capacité et second choix en une passe (§4.6), nouvel état H (§4.7) ;
- `distribution_stationnaire` et `calibrer_v0` : état initial de la partie (H et V0 en période 0).

Notations des tableaux : N archétypes, B marques du marché, J = B + 1 états de fidélité
(0 = aucune marque l'an passé, b + 1 = marque b), K attributs, C canaux.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from scipy.optimize import brentq

from ..erreurs import ErreurScenario
from ..etat import EtatMarche, FideliteSegment, figer
from ..graines import Graines
from ..population import Population, tirer_population
from ..registre import Registre
from .communs import attributs_du_marche, par_cle, par_segment, segments_du_marche
from .contexte import Contexte, Sortie


# ----------------------------------------------------------------------------------------
# Données d'un segment
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class ParametresSegment:
    ideal: np.ndarray  # (K,) z̄
    sigma_ideal: np.ndarray  # (K,)
    lambdas: np.ndarray  # (K,)
    importances: np.ndarray  # (K,) ω̄
    omega_prix: float
    tau: float
    prix_ideal: float  # p̂
    prix_reserve_mediane: float  # multiple de p̂
    sigma_prix_reserve: float
    beta_haut: float
    beta_bas: float
    gamma0: float
    alpha_activation: float
    theta: float
    psi: float
    h: float
    mu: float
    v0: float
    preferences_canaux: np.ndarray  # (C,) π_{s,c}


@dataclasses.dataclass(frozen=True)
class Offre:
    """Offre vue par un segment."""

    marques: tuple[str, ...]
    perceptions: np.ndarray  # (B, K) q
    prix_effectif: np.ndarray  # (B,) p̃_{b,s}
    notoriete: np.ndarray  # (B,) a_{s,b}
    couverture: np.ndarray  # (B, C)
    activation: np.ndarray  # (B,) Act
    inertie: np.ndarray  # (B,) γ_{s,b}


@dataclasses.dataclass(frozen=True)
class Archetypes:
    ideaux: np.ndarray  # (N, K)
    importances: np.ndarray  # (N, K)
    importance_prix: np.ndarray  # (N,)
    prix_reserve: np.ndarray  # (N,)


def archetypes(pop: Population, p: ParametresSegment) -> Archetypes:
    k = len(p.ideal)
    t = p.tau
    return Archetypes(
        ideaux=np.clip(p.ideal[None, :] + p.sigma_ideal[None, :] * pop.e, 1.0, 7.0),
        importances=p.importances[None, :] * np.exp(t * pop.eta[:, :k] - t * t / 2),
        importance_prix=p.omega_prix * np.exp(t * pop.eta[:, k] - t * t / 2),
        prix_reserve=p.prix_ideal * p.prix_reserve_mediane * np.exp(p.sigma_prix_reserve * pop.zeta),
    )


# ----------------------------------------------------------------------------------------
# Utilités et probabilités
# ----------------------------------------------------------------------------------------
def ecart_attributs(ideaux: np.ndarray, perceptions: np.ndarray, lambdas: np.ndarray) -> np.ndarray:
    """d_{i,b,k} (§4.2), de forme (N, B, K)."""
    diff = ideaux[:, None, :] - perceptions[None, :, :]
    return np.maximum(0.0, diff) ** 2 + lambdas[None, None, :] * np.maximum(0.0, -diff) ** 2


def ecart_prix(prix_effectif: np.ndarray, p: ParametresSegment) -> np.ndarray:
    """d^prix_b (§4.3), de forme (B,) : forme linéaire à coude autour du prix idéal (commun au segment).

    Au-dessus du prix idéal, l'écart est une perte (β↑) ; en dessous, un gain plus faible (β↓ = β↑ / 2
    environ : aversion à la perte). Pour un segment qui lit le prix comme un signal de qualité,
    β↓ diminue et peut devenir négatif : un prix trop bas devient une perte.
    """
    x = np.log(prix_effectif / p.prix_ideal)
    return p.beta_haut * np.maximum(0.0, x) - p.beta_bas * np.maximum(0.0, -x)


def facteur_similarite(offre: Offre, p: ParametresSegment) -> np.ndarray:
    """CF_b du C-logit (§4.4) : 0 pour une marque isolée, ln 2 pour deux clones parfaits."""
    dq = offre.perceptions[:, None, :] - offre.perceptions[None, :, :]
    lp = np.log(offre.prix_effectif)
    dist2 = (p.importances[None, None, :] * dq**2).sum(axis=2) + p.omega_prix * (lp[:, None] - lp[None, :]) ** 2
    similarite = np.exp(-dist2 / (p.h * p.h))
    return np.log((similarite**p.psi).sum(axis=1))


def utilites(a: Archetypes, offre: Offre, p: ParametresSegment) -> tuple[np.ndarray, np.ndarray]:
    """V_{i,b|j} de forme (N, J, B) et V_{0|j} de forme (J,) (§4.4)."""
    b = len(offre.marques)
    base = (
        -(a.importances[:, None, :] * ecart_attributs(a.ideaux, offre.perceptions, p.lambdas)).sum(axis=2)
        - a.importance_prix[:, None] * ecart_prix(offre.prix_effectif, p)[None, :]
        - p.theta * facteur_similarite(offre, p)[None, :]
    )
    fidele = np.zeros((b + 1, b))
    fidele[1:, :] = np.eye(b)
    v = (
        base[:, None, :]
        + offre.inertie[None, None, :] * fidele[None, :, :]
        + p.alpha_activation * offre.activation[None, None, :] * (1.0 - fidele[None, :, :])
    )
    v0 = np.full(b + 1, p.v0)
    v0[0] += p.gamma0
    return v, v0


def probabilites(a: Archetypes, offre: Offre, p: ParametresSegment) -> tuple[np.ndarray, np.ndarray]:
    """P_{i,b|j,c} de forme (N, J, B, C) et P_{i,0|j,c} de forme (N, J, C) (§4.5)."""
    b = len(offre.marques)
    v, v0 = utilites(a, offre, p)
    connue = np.where(np.eye(b + 1, b, k=-1) > 0, 1.0, offre.notoriete[None, :])  # (J, B) : A_{s,b|j}
    accessible = (offre.prix_effectif[None, :] <= a.prix_reserve[:, None]).astype(float)  # (N, B)
    c = connue[None, :, :, None] * offre.couverture[None, None, :, :] * accessible[:, None, :, None]  # (N, J, B, C)
    u = p.mu * v
    u0 = p.mu * v0
    # stabilisation : on retranche le maximum des utilités des options envisageables (non-achat compris)
    envisageable = connue[None, :, :] * accessible[:, None, :] * (offre.couverture.max(axis=1) > 0)[None, None, :]
    m = np.maximum(u0[None, :], np.where(envisageable > 0, u, -np.inf).max(axis=2))  # (N, J)
    num = c * np.exp(u - m[:, :, None])[..., None]
    e0 = np.exp(u0[None, :] - m)[..., None]  # (N, J, 1)
    den = e0 + num.sum(axis=2)  # (N, J, C)
    prob = num / den[:, :, None, :]
    prob0 = np.broadcast_to(e0, den.shape) / den
    # Disponibilité exacte de la marque achetée l'an passé (D21) : avec la probabilité cov_{b,c}, elle est
    # présente dans le canal ; sinon le client choisit parmi les autres options (forme d'attraction).
    idx = np.arange(b)
    cov = offre.couverture[None, :, :]  # (1, B, C) : marque b pour l'état j = b + 1
    e_propre = (np.exp(u[:, idx + 1, idx] - m[:, 1:]) * accessible)[:, :, None]  # (N, B, 1)
    reste = np.maximum(den[:, 1:, :] - e_propre * cov, np.finfo(float).tiny)  # (N, B, C)
    avec = cov / (reste + e_propre)
    sans = (1.0 - cov) / reste
    prob = prob.copy()
    prob[:, 1:] = num[:, 1:] * (avec + sans)[:, :, None, :]
    prob[:, idx + 1, idx, :] = (e_propre * avec)
    prob0 = prob0.copy()
    prob0[:, 1:] = e0[:, 1:] * (avec + sans)
    return prob, prob0


def parts_par_canal(prob: np.ndarray, h: np.ndarray) -> np.ndarray:
    """Probabilité de choisir b dans le canal c, agrégée sur l'état de fidélité : (N, B, C)."""
    return np.einsum("nj,njbc->nbc", h, prob)


def distribution_stationnaire(prob: np.ndarray, prob0: np.ndarray, pi: np.ndarray) -> np.ndarray:
    """Distribution stationnaire de la chaîne de fidélité de chaque archétype : (N, J).

    La transition j -> b est Σ_c π_c P_{b|j,c}. Le non-achat est accessible depuis tout état :
    la chaîne a une seule classe récurrente et la distribution stationnaire est unique.
    """
    n, j = prob0.shape[0], prob0.shape[1]
    t = np.empty((n, j, j))
    t[:, :, 0] = prob0 @ pi
    t[:, :, 1:] = prob @ pi
    a = np.transpose(t, (0, 2, 1)) - np.eye(j)[None]
    a[:, -1, :] = 1.0
    rhs = np.zeros((n, j, 1))
    rhs[:, -1, 0] = 1.0
    h = np.linalg.solve(a, rhs)[..., 0]
    h = np.clip(h, 0.0, None)
    return h / h.sum(axis=1, keepdims=True)


# ----------------------------------------------------------------------------------------
# Capacité, second choix, fidélité (§4.6–4.7)
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class EntreeRationnement:
    parts: np.ndarray  # (N, B, C) Pc
    potentiel: float  # P_{s,t}
    pi: np.ndarray  # (C,)


@dataclasses.dataclass(frozen=True)
class ResultatRationnement:
    demande: list[np.ndarray]  # par segment, (B, C)
    ventes: list[np.ndarray]  # par segment, (B, C)
    fidelite: list[np.ndarray]  # par segment, (N, J)
    ventes_perdues: np.ndarray  # (B,)
    reports_recus: np.ndarray  # (B,)


def rationner(segments: Sequence[EntreeRationnement], plafonds: np.ndarray) -> ResultatRationnement:
    """Taux de service κ_b commun à tous les segments et canaux, puis second choix en une passe.

    Les clients non servis de b re-choisissent dans le même canal parmi les autres marques,
    selon P_l / (1 − P_b) ; le report est limité par la capacité résiduelle de chaque marque,
    le reste part vers l'option extérieure.
    """
    demandes = [s.potentiel * s.pi[None, :] * s.parts.mean(axis=0) for s in segments]
    d_tot = sum(d.sum(axis=1) for d in demandes) if demandes else np.zeros_like(plafonds)
    kappa = np.where(d_tot > plafonds, plafonds / np.where(d_tot > 0, d_tot, 1.0), 1.0)

    extras = []
    for s in segments:
        non_servi = (1.0 - kappa)[None, :, None] * s.parts
        ratio = non_servi / np.maximum(1.0 - s.parts, 1e-12)
        extras.append(s.parts * (ratio.sum(axis=1, keepdims=True) - ratio))  # (N, B, C)
    e_seg = [s.potentiel * s.pi[None, :] * x.mean(axis=0) for s, x in zip(segments, extras)]
    e_tot = sum(e.sum(axis=1) for e in e_seg) if e_seg else np.zeros_like(plafonds)
    residuel = np.maximum(0.0, plafonds - kappa * d_tot)
    eta = np.where(e_tot > 0, np.minimum(1.0, residuel / np.where(e_tot > 0, e_tot, 1.0)), 0.0)

    ventes, fidelite = [], []
    for s, d, x, e in zip(segments, demandes, extras, e_seg):
        ventes.append(kappa[:, None] * d + eta[:, None] * e)
        servie = (kappa[None, :, None] * s.parts + eta[None, :, None] * x) @ s.pi  # (N, B)
        h = np.empty((servie.shape[0], servie.shape[1] + 1))
        h[:, 1:] = servie
        h[:, 0] = np.clip(1.0 - servie.sum(axis=1), 0.0, 1.0)
        fidelite.append(h)
    return ResultatRationnement(
        demande=demandes,
        ventes=ventes,
        fidelite=fidelite,
        ventes_perdues=(1.0 - kappa) * d_tot,
        reports_recus=eta * e_tot,
    )


def calibrer_v0(
    a: Archetypes, offre: Offre, p: ParametresSegment, penetration_cible: float, iterations: int = 80
) -> tuple[float, np.ndarray]:
    """V0 tel que la part d'acheteurs à l'équilibre de l'offre initiale égale la cible (M05 §4.2).

    Renvoie (V0, H stationnaire). La pénétration décroît avec V0 : encadrement, puis méthode
    de Brent (déterministe).
    """

    def penetration(v0: float) -> tuple[float, np.ndarray]:
        q = dataclasses.replace(p, v0=v0)
        prob, prob0 = probabilites(a, offre, q)
        h = distribution_stationnaire(prob, prob0, p.preferences_canaux)
        return 1.0 - float(h[:, 0].mean()), h

    bas, haut = -10.0, 10.0
    for _ in range(40):
        if penetration(bas)[0] >= penetration_cible:
            break
        bas *= 2
    for _ in range(40):
        if penetration(haut)[0] <= penetration_cible:
            break
        haut *= 2
    try:
        v0 = brentq(lambda v: penetration(v)[0] - penetration_cible, bas, haut, xtol=1e-12, rtol=1e-12, maxiter=iterations)
    except ValueError:
        v0 = haut if penetration(haut)[0] > penetration_cible else bas
    atteinte, h = penetration(v0)
    if abs(atteinte - penetration_cible) > 1e-4:
        raise ErreurScenario(
            f"pénétration cible {penetration_cible:.3f} inatteignable avec l'offre initiale (obtenue : {atteinte:.3f})"
        )
    return v0, h


# ----------------------------------------------------------------------------------------
# Construction des données à partir du registre et de l'état
# ----------------------------------------------------------------------------------------
def canaux(registre: Registre) -> list[str]:
    return list(registre.monde["canaux"])


def remises(registre: Registre) -> np.ndarray:
    return np.array([registre.groupe("m04.canaux")[c]["remise"] for c in canaux(registre)], dtype=float)


def _vecteur(valeur: Any, cles: Sequence[str], contexte: str) -> np.ndarray:
    return np.array([float(par_cle(valeur, k, contexte)) for k in cles], dtype=float)


def parametres_segment(registre: Registre, env: Any, marche: str, segment: str, v0: float, utiles: Mapping[str, bool]) -> ParametresSegment:
    """`utiles` : indique si l'activation est non nulle (sinon α n'est pas lu)."""
    attributs = attributs_du_marche(registre, marche)
    types = registre.monde["marches"][marche]["attributs"]
    lam_int = par_segment(registre, "m01.lambda_interieur", segment)
    lam_mon = par_segment(registre, "m01.lambda_monotone", segment)
    lambdas = np.array([lam_mon if types[k]["type"] == "monotone" else lam_int for k in attributs])
    ratio = float(par_segment(registre, "m01.ratio_beta_prix", segment))
    pi = _vecteur(par_segment(registre, "m01.preferences_canaux", segment), canaux(registre), f"m01.preferences_canaux.{segment}")
    if abs(pi.sum() - 1.0) > 1e-9:
        raise ErreurScenario(f"m01.preferences_canaux.{segment} : les préférences doivent totaliser 1")
    return ParametresSegment(
        ideal=_vecteur(env.ideaux[segment], attributs, f"idéaux de {segment}"),
        sigma_ideal=_vecteur(par_segment(registre, "m01.sigma_ideal", segment), attributs, f"m01.sigma_ideal.{segment}"),
        lambdas=lambdas,
        importances=_vecteur(env.importances[segment], attributs, f"importances de {segment}"),
        omega_prix=float(par_segment(registre, "m01.omega_prix", segment)),
        tau=float(par_segment(registre, "m01.tau_importances", segment)),
        prix_ideal=float(env.prix_ideal[segment]),
        prix_reserve_mediane=float(par_segment(registre, "m01.prix_reserve_mediane", segment)),
        sigma_prix_reserve=float(par_segment(registre, "m01.sigma_prix_reserve", segment)),
        beta_haut=1.0,
        beta_bas=(1.0 - float(par_segment(registre, "m01.signal_qualite_prix", segment))) / ratio,
        gamma0=float(par_segment(registre, "m01.gamma_non_achat", segment)),
        alpha_activation=float(par_segment(registre, "m01.alpha_activation", segment)) if utiles.get("activation") else 0.0,
        theta=float(par_segment(registre, "m01.theta_commonality", segment)),
        psi=float(par_segment(registre, "m01.psi_similarite", segment)),
        h=float(par_segment(registre, "m01.h_similarite", segment)),
        mu=float(par_segment(registre, "m01.mu_echelle", segment)),
        v0=float(v0),
        preferences_canaux=pi,
    )


def construire_offre(
    registre: Registre,
    marques: Sequence[str],
    segment: str,
    pi: np.ndarray,
    attributs: Sequence[str],
    perceptions: Mapping[str, Mapping[str, float]],
    prix: Mapping[str, float],
    notoriete: Mapping[str, Mapping[str, float]],
    activation: Mapping[str, Mapping[str, float]],
    couverture: Mapping[str, Mapping[str, float]],
    reussite_client: frozenset[str],
    ecart_promesse: Mapping[str, float],
) -> Offre:
    """Offre du marché vue par le segment, avec l'inertie γ_{s,b} = γ_s (1 + ρ R_b) max(0, 1 − ϑ G_b)."""
    gamma = float(par_segment(registre, "m01.gamma_inertie", segment))
    rho = float(registre.valeur("m03.initiatives.reussite_client")) if reussite_client & set(marques) else 0.0
    g = np.array([float(ecart_promesse.get(b, 0.0)) for b in marques])
    vartheta = float(registre.valeur("m01.theta_deception")) if g.any() else 0.0
    r = np.array([1.0 if b in reussite_client else 0.0 for b in marques])
    facteur_canal = float(pi @ (1.0 - remises(registre)))
    return Offre(
        marques=tuple(marques),
        perceptions=np.array([[perceptions[b][k] for k in attributs] for b in marques], dtype=float),
        prix_effectif=np.array([prix[b] * facteur_canal for b in marques], dtype=float),
        notoriete=np.array([notoriete[b][segment] for b in marques], dtype=float),
        couverture=np.array([[couverture[b][c] for c in canaux(registre)] for b in marques], dtype=float),
        activation=np.array([activation.get(b, {}).get(segment, 0.0) for b in marques], dtype=float),
        inertie=gamma * (1.0 + rho * r) * np.maximum(0.0, 1.0 - vartheta * g),
    )


def fidelite_remappee(prec: FideliteSegment | None, marques: Sequence[str], n: int) -> np.ndarray:
    """H_{t−1} réordonné selon les marques actives : marque retirée -> non-achat ; nouvelle marque -> 0 (§4.7)."""
    h = np.zeros((n, len(marques) + 1))
    if prec is None:
        h[:, 0] = 1.0
        return h
    if prec.h.shape[0] != n:
        raise ErreurScenario("le nombre d'archétypes a changé en cours de partie")
    h[:, 0] = prec.h[:, 0]
    index = {b: i + 1 for i, b in enumerate(prec.marques)}
    for col, b in enumerate(marques, start=1):
        if b in index:
            h[:, col] = prec.h[:, index.pop(b)]
    for i in index.values():
        h[:, 0] += prec.h[:, i]
    return h


@dataclasses.dataclass(frozen=True)
class DonneesMarche:
    """Tout ce qu'il faut pour calculer un marché pendant une période."""

    registre: Registre
    graines: Graines
    env: Any
    v0: Mapping[str, float]
    potentiel: Mapping[str, float]
    marques_par_marche: Mapping[str, Sequence[str]]
    perceptions: Mapping[str, Mapping[str, float]]
    prix: Mapping[str, float]
    notoriete: Mapping[str, Mapping[str, float]]
    activation: Mapping[str, Mapping[str, float]]
    couverture: Mapping[str, Mapping[str, float]]
    reussite_client: frozenset[str]
    ecart_promesse: Mapping[str, float]
    # segment -> marques exclues (réglementation en vigueur, sanction « exclusion », M10 §4.5)
    exclusions: Mapping[str, frozenset[str]] = dataclasses.field(default_factory=dict)


def exclusions_reglementaires(env: Any, portefeuille: Any, periode: int) -> dict[str, frozenset[str]]:
    """Marques non conformes à une réglementation en vigueur : hors de l'ensemble de considération des
    segments du périmètre (elles ne sont plus achetables), M10 §4.5 (a)."""
    sortie: dict[str, frozenset[str]] = {}
    for e in getattr(env, "evenements", ()):
        if e["code"] == "EV-REG" and e["sanction"] == "exclusion" and periode >= e["periode_effet"]:
            exclues = frozenset(portefeuille.non_conformes.get(e["id"], ()))
            for s in e["segments"]:
                sortie[s] = sortie.get(s, frozenset()) | exclues
    return {s: v for s, v in sortie.items() if v}


def preparer_segment(d: DonneesMarche, marche: str, segment: str, v0: float) -> tuple[Archetypes, Offre, ParametresSegment]:
    registre = d.registre
    attributs = attributs_du_marche(registre, marche)
    activation_non_nulle = any(v for b in d.marques_par_marche[marche] for v in d.activation.get(b, {}).values())
    p = parametres_segment(registre, d.env, marche, segment, v0, {"activation": activation_non_nulle})
    offre = construire_offre(
        registre, d.marques_par_marche[marche], segment, p.preferences_canaux, attributs, d.perceptions, d.prix,
        d.notoriete, d.activation, d.couverture, d.reussite_client, d.ecart_promesse,
    )
    exclues = d.exclusions.get(segment)
    if exclues:
        garde = np.array([0.0 if b in exclues else 1.0 for b in offre.marques])
        offre = dataclasses.replace(offre, couverture=offre.couverture * garde[:, None])
    n = int(registre.valeur("m01.n_archetypes"))
    pop = tirer_population(d.graines, marche, segment, n, len(attributs))
    return archetypes(pop, p), offre, p


def v0_offre_reference(registre: Registre, graines: Graines, env: Any, marche: str, segment: str, penetration: float) -> float:
    """V0 d'un segment sans offre en période 0 (marché émergent) : calibré pour qu'une **offre de référence**
    (une marque à l'idéal moyen du segment, au prix idéal, connue de tous et présente dans tous les canaux)
    atteigne la pénétration cible parmi les clients éveillés (M05 §4.2, journal D28)."""
    attributs = attributs_du_marche(registre, marche)
    p = parametres_segment(registre, env, marche, segment, 0.0, {"activation": False})
    offre = Offre(
        marques=("reference",),
        perceptions=p.ideal[None, :].copy(),
        prix_effectif=np.array([p.prix_ideal]),
        notoriete=np.ones(1),
        couverture=np.ones((1, len(canaux(registre)))),
        activation=np.zeros(1),
        inertie=np.array([float(par_segment(registre, "m01.gamma_inertie", segment))]),
    )
    pop = tirer_population(graines, marche, segment, int(registre.valeur("m01.n_archetypes")), len(attributs))
    v0, _ = calibrer_v0(archetypes(pop, p), offre, p, penetration)
    return v0


def _segments_actifs(d: DonneesMarche, marche: str) -> list[str]:
    if not d.marques_par_marche.get(marche):
        return []
    return [s for s in segments_du_marche(d.registre, marche) if d.potentiel.get(s, 0.0) > 0.0]


def _etat_marche(
    d: DonneesMarche,
    resultats: Mapping[str, tuple[Sequence[str], Sequence[str], ResultatRationnement]],
) -> EtatMarche:
    registre = d.registre
    noms_canaux = canaux(registre)
    facteurs = 1.0 - remises(registre)
    fidelite, demande, ventes, perdues, reports, prix_payes = {}, {}, {}, {}, {}, {}
    for marche, (marques, segments, r) in sorted(resultats.items()):
        for b, l, x in zip(marques, r.ventes_perdues, r.reports_recus):
            perdues[b] = float(l)
            reports[b] = float(x)
            demande.setdefault(b, {})
            ventes.setdefault(b, {})
        for s, dem, ven, h in zip(segments, r.demande, r.ventes, r.fidelite):
            fidelite[s] = FideliteSegment(marques=tuple(marques), h=h)
            for i, b in enumerate(marques):
                demande[b][s] = {c: float(dem[i, k]) for k, c in enumerate(noms_canaux)}
                ventes[b][s] = {c: float(ven[i, k]) for k, c in enumerate(noms_canaux)}
            total = float(ven.sum())
            if total > 0:
                montants = ven * (np.array([d.prix[b] for b in marques])[:, None] * facteurs[None, :])
                prix_payes[s] = float(montants.sum() / total)
    ventes_canal = {b: {c: sum(par_seg[c] for par_seg in v.values()) for c in noms_canaux} for b, v in ventes.items()}
    return EtatMarche(
        ventes_canal=figer(ventes_canal),
        fidelite=figer(fidelite),
        demande=figer(demande),
        ventes=figer(ventes),
        ventes_perdues=figer(perdues),
        reports_recus=figer(reports),
        prix_payes=figer(prix_payes),
    )


def calculer_marche(d: DonneesMarche, fidelite_prec: Mapping[str, FideliteSegment], plafonds: Mapping[str, float]) -> EtatMarche:
    """Une période de M01 pour tous les marchés : demande, capacité, second choix, fidélité."""
    resultats = {}
    for marche in sorted(d.marques_par_marche):
        segments = _segments_actifs(d, marche)
        if not segments:
            continue
        marques = list(d.marques_par_marche[marche])
        entrees = []
        for s in segments:
            a, offre, p = preparer_segment(d, marche, s, d.v0[s])
            prob, _prob0 = probabilites(a, offre, p)
            h = fidelite_remappee(fidelite_prec.get(s), marques, a.ideaux.shape[0])
            entrees.append(EntreeRationnement(parts_par_canal(prob, h), float(d.potentiel[s]), p.preferences_canaux))
        k = np.array([float(plafonds.get(b, 0.0)) for b in marques])
        resultats[marche] = (marques, segments, rationner(entrees, k))
    return _etat_marche(d, resultats)


def marche_initial(d: DonneesMarche, penetration: Mapping[str, float]) -> tuple[EtatMarche, dict[str, float]]:
    """Période 0 : V0 calibré sur la pénétration cible, H = distribution stationnaire de l'offre initiale.

    Les ventes de la période 0 sont les intentions à l'équilibre, sans contrainte de capacité.
    Renvoie l'état du marché et V0 par segment.
    """
    v0s: dict[str, float] = {}
    resultats = {}
    for marche in sorted(d.marques_par_marche):
        segments = _segments_actifs(d, marche)
        if not segments:
            continue
        marques = list(d.marques_par_marche[marche])
        entrees = []
        for s in segments:
            a, offre, p = preparer_segment(d, marche, s, 0.0)
            v0, h = calibrer_v0(a, offre, p, float(penetration[s]))
            v0s[s] = v0
            prob, _ = probabilites(a, offre, dataclasses.replace(p, v0=v0))
            entrees.append(EntreeRationnement(parts_par_canal(prob, h), float(d.potentiel[s]), p.preferences_canaux))
        r = rationner(entrees, np.full(len(marques), math.inf))
        resultats[marche] = (marques, segments, r)
    return _etat_marche(d, resultats), v0s


# ----------------------------------------------------------------------------------------
# Étape 8 du pipeline
# ----------------------------------------------------------------------------------------
def donnees_depuis_contexte(ctx: Contexte) -> DonneesMarche:
    env = ctx.courant("env")
    demande = ctx.courant("demande")
    portefeuille = ctx.courant("portefeuille")
    perceptions = ctx.courant("perceptions")
    communication = ctx.courant("communication")
    distribution = ctx.courant("distribution")
    prec_perceptions = ctx.precedent.sous_etats.get("perceptions")
    marques_par_marche: dict[str, list[str]] = {}
    for m in sorted(portefeuille.actives(), key=lambda m: m.id):
        marques_par_marche.setdefault(m.marche, []).append(m.id)
    formulaires = [dec.formulaires for _f, dec in sorted(ctx.decisions.items())]
    return DonneesMarche(
        registre=ctx.registre,
        graines=ctx.graines,
        env=env,
        v0=demande.v0,
        potentiel=demande.potentiel,
        marques_par_marche=marques_par_marche,
        perceptions=perceptions.perceptions,
        prix={b: mix["prix"] for f in formulaires for b, mix in f["mix"].items()},
        notoriete=communication.notoriete,
        activation=communication.activation,
        couverture=distribution.couverture,
        reussite_client=frozenset(i["marque"] for f in formulaires for i in f["initiatives"] if i["type"] == "reussite_client"),
        ecart_promesse=prec_perceptions.ecart_promesse if prec_perceptions is not None else {},
        exclusions=exclusions_reglementaires(env, portefeuille, ctx.periode),
    )


def executer(ctx: Contexte) -> Sortie:
    prec = ctx.precedent.sous_etats.get("marche")
    marche = calculer_marche(
        donnees_depuis_contexte(ctx),
        prec.fidelite if prec is not None else {},
        ctx.courant("capacite").plafond,
    )
    return Sortie(sous_etats={"marche": marche})


def donnees_depuis_etat(etat: Any, registre: Registre, graines: Graines) -> DonneesMarche:
    """Données de marché reconstruites depuis un état complet (rejeux, études, tests)."""
    portefeuille = etat.sous_etat("portefeuille")
    marques_par_marche: dict[str, list[str]] = {}
    for m in sorted(portefeuille.actives(), key=lambda m: m.id):
        marques_par_marche.setdefault(m.marche, []).append(m.id)
    formulaires = [d.formulaires for _f, d in sorted(etat.decisions_appliquees.items())]
    communication = etat.sous_etat("communication")
    return DonneesMarche(
        registre=registre,
        graines=graines,
        env=etat.sous_etat("env"),
        v0=etat.sous_etat("demande").v0,
        potentiel=etat.sous_etat("demande").potentiel,
        marques_par_marche=marques_par_marche,
        perceptions=etat.sous_etat("perceptions").perceptions,
        prix={b: mix["prix"] for f in formulaires for b, mix in f["mix"].items()},
        notoriete=communication.notoriete,
        activation=communication.activation,
        couverture=etat.sous_etat("distribution").couverture,
        reussite_client=frozenset(i["marque"] for f in formulaires for i in f["initiatives"] if i["type"] == "reussite_client"),
        ecart_promesse=etat.sous_etat("perceptions").ecart_promesse,
        exclusions=exclusions_reglementaires(etat.sous_etat("env"), portefeuille, etat.periode),
    )
