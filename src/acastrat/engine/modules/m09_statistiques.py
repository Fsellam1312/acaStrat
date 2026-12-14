"""Outils statistiques des études de marché (M09) : estimateurs, MDS, Procrustes, plan conjoint.

Fonctions pures sur des tableaux NumPy, sans aléa caché : tout tirage passe par un
générateur fourni par l'appelant.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

Z95 = 1.959963984540054  # quantile 97,5 % de la loi normale


# ----------------------------------------------------------------------------------------
# Proportions et moyennes
# ----------------------------------------------------------------------------------------
def wilson(succes: int, n: int, z: float = Z95) -> tuple[float, float, float]:
    """Proportion et intervalle de confiance de Wilson (1927). n = 0 : (0, 0, 1)."""
    if n <= 0:
        return 0.0, 0.0, 1.0
    p = succes / n
    z2 = z * z
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    demi = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return p, max(0.0, centre - demi), min(1.0, centre + demi)


def moyenne_et_erreur(x: np.ndarray) -> tuple[float, float]:
    """Moyenne et erreur type (écart type corrigé / √n). Moins de deux observations : erreur type nulle."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return 0.0, 0.0
    if x.size == 1:
        return float(x[0]), 0.0
    return float(x.mean()), float(x.std(ddof=1) / math.sqrt(x.size))


def bruit_lognormal(rng: np.random.Generator, sigma: float, taille: int | tuple[int, ...] | None = None) -> np.ndarray | float:
    """Facteur multiplicatif exp(σ Z), de médiane 1."""
    return np.exp(sigma * rng.standard_normal(taille))


# ----------------------------------------------------------------------------------------
# Régression isotone (pool adjacent violators)
# ----------------------------------------------------------------------------------------
def isotone(y: np.ndarray, poids: np.ndarray) -> np.ndarray:
    """Ajustement croissant de y (ordre donné) aux moindres carrés pondérés."""
    blocs_v: list[float] = []
    blocs_w: list[float] = []
    blocs_n: list[int] = []
    for v, w in zip(np.asarray(y, float), np.asarray(poids, float)):
        blocs_v.append(v)
        blocs_w.append(w)
        blocs_n.append(1)
        while len(blocs_v) > 1 and blocs_v[-2] > blocs_v[-1]:
            w2 = blocs_w[-2] + blocs_w[-1]
            v2 = (blocs_v[-2] * blocs_w[-2] + blocs_v[-1] * blocs_w[-1]) / w2 if w2 > 0 else (blocs_v[-2] + blocs_v[-1]) / 2
            n2 = blocs_n[-2] + blocs_n[-1]
            del blocs_v[-1], blocs_w[-1], blocs_n[-1]
            blocs_v[-1], blocs_w[-1], blocs_n[-1] = v2, w2, n2
    return np.repeat(np.array(blocs_v), blocs_n)


# ----------------------------------------------------------------------------------------
# MDS par SMACOF (de Leeuw 1977), métrique ou non métrique (Kruskal 1964)
# ----------------------------------------------------------------------------------------
def _distances(x: np.ndarray) -> np.ndarray:
    diff = x[:, None, :] - x[None, :, :]
    return np.sqrt((diff**2).sum(axis=2))


def torgerson(delta: np.ndarray, dimensions: int) -> np.ndarray:
    """MDS classique (configuration initiale)."""
    n = delta.shape[0]
    j = np.eye(n) - np.ones((n, n)) / n
    b = -0.5 * j @ (delta**2) @ j
    valeurs, vecteurs = np.linalg.eigh(b)
    ordre = np.argsort(valeurs)[::-1][:dimensions]
    return vecteurs[:, ordre] * np.sqrt(np.maximum(valeurs[ordre], 1e-12))


def smacof(
    delta: np.ndarray,
    poids: np.ndarray,
    dimensions: int,
    rng: np.random.Generator,
    initialisations: int,
    iterations: int = 300,
    tolerance: float = 1e-7,
    metrique: bool = False,
) -> tuple[np.ndarray, float]:
    """Configuration (n, dimensions) et stress-1 de Kruskal.

    `delta` : dissimilarités moyennes (symétriques) ; `poids` : poids des paires (0 = paire non observée).
    Métrique : les disparités sont les dissimilarités elles-mêmes (échelle d'intervalles, origine fixée par
    l'appelant). Non métrique : régression isotone des distances sur l'ordre des dissimilarités (ordre stable
    pour les ex aequo). Première initialisation : MDS classique ; les suivantes : aléatoires.
    """
    n = delta.shape[0]
    iu = np.triu_indices(n, 1)
    w = poids[iu]
    ordre = np.lexsort((np.arange(len(w)), delta[iu]))
    v = -np.where(np.eye(n) > 0, 0.0, poids)
    v[np.diag_indices(n)] = -v.sum(axis=1)
    v_plus = np.linalg.pinv(v)
    norme = float(w.sum())
    meilleur, meilleur_stress = None, math.inf
    rempli = np.where(poids > 0, delta, delta[iu][w > 0].mean() if (w > 0).any() else 1.0)
    np.fill_diagonal(rempli, 0.0)
    for essai in range(initialisations):
        x = torgerson(rempli, dimensions) if essai == 0 else rng.standard_normal((n, dimensions))
        stress_prec = math.inf
        for _ in range(iterations):
            d = _distances(x)
            dd = d[iu]
            if metrique:
                dhat = delta[iu].astype(float).copy()
            else:
                dhat = np.empty_like(dd)
                dhat[ordre] = isotone(dd[ordre], w[ordre])
            echelle = math.sqrt(norme / max(float((w * dhat**2).sum()), 1e-300))
            dhat *= echelle
            stress = math.sqrt(float((w * (dd - dhat) ** 2).sum()) / max(float((w * dd**2).sum()), 1e-300))
            mat = np.zeros((n, n))
            mat[iu] = dhat
            mat = mat + mat.T
            ratio = np.where(d > 1e-12, mat / np.where(d > 1e-12, d, 1.0), 0.0)
            b = -poids * ratio
            np.fill_diagonal(b, 0.0)
            b[np.diag_indices(n)] = -b.sum(axis=1)
            x = v_plus @ b @ x
            if stress_prec - stress < tolerance:
                break
            stress_prec = stress
        if stress < meilleur_stress:
            meilleur, meilleur_stress = x, stress
    return meilleur, float(meilleur_stress)


def procrustes(x: np.ndarray, cible: np.ndarray) -> np.ndarray:
    """Rotation (réflexion permise), homothétie et translation de x vers la cible, aux moindres carrés."""
    mx, mc = x.mean(axis=0), cible.mean(axis=0)
    xc, cc = x - mx, cible - mc
    u, s, vt = np.linalg.svd(xc.T @ cc)
    r = u @ vt
    echelle = float(s.sum() / max(float((xc**2).sum()), 1e-300))
    return echelle * xc @ r + mc


def correlation(a: np.ndarray, b: np.ndarray) -> float:
    a, b = np.ravel(a), np.ravel(b)
    a, b = a - a.mean(), b - b.mean()
    den = math.sqrt(float((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 0 else 0.0


# ----------------------------------------------------------------------------------------
# Plan orthogonal L16 (4^5) et estimation conjointe
# ----------------------------------------------------------------------------------------
_MULT_GF4 = np.array([[0, 0, 0, 0], [0, 1, 2, 3], [0, 2, 3, 1], [0, 3, 1, 2]])


def plan_l16() -> np.ndarray:
    """Tableau orthogonal L16(4^5) construit sur le corps à 4 éléments : colonnes a, b, a+b, a+2b, a+3b."""
    lignes = []
    for a in range(4):
        for b in range(4):
            lignes.append([a, b, a ^ b, a ^ _MULT_GF4[2, b], a ^ _MULT_GF4[3, b]])
    return np.array(lignes, dtype=int)


def codage_effets(plan: np.ndarray, niveaux: int) -> np.ndarray:
    """Matrice de régression : constante puis indicatrices des niveaux 1..L−1 de chaque attribut."""
    colonnes = [np.ones(plan.shape[0])]
    for j in range(plan.shape[1]):
        for niv in range(1, niveaux):
            colonnes.append((plan[:, j] == niv).astype(float))
    return np.column_stack(colonnes)


def utilites_partielles(plan: np.ndarray, rangs: np.ndarray, niveaux: int) -> np.ndarray:
    """Moindres carrés des rangs (r répondants × profils) : utilités partielles (attributs × niveaux), niveau 0 = 0."""
    x = codage_effets(plan, niveaux)
    xx = np.vstack([x] * rangs.shape[0])
    beta, *_ = np.linalg.lstsq(xx, rangs.reshape(-1), rcond=None)
    pw = np.zeros((plan.shape[1], niveaux))
    pw[:, 1:] = beta[1:].reshape(plan.shape[1], niveaux - 1)
    return pw


def importances_relatives(pw: np.ndarray) -> np.ndarray:
    etendues = pw.max(axis=1) - pw.min(axis=1)
    total = etendues.sum()
    return etendues / total if total > 0 else np.full(len(etendues), 1.0 / len(etendues))


def rangs(valeurs: np.ndarray) -> np.ndarray:
    """Rangs 1..n le long du dernier axe (n = meilleur)."""
    return np.argsort(np.argsort(valeurs, axis=-1, kind="stable"), axis=-1, kind="stable").astype(float) + 1.0


def ordre_identique(a: Sequence[float], b: Sequence[float]) -> bool:
    return list(np.argsort(-np.asarray(a), kind="stable")) == list(np.argsort(-np.asarray(b), kind="stable"))


def logit_ordonne(plan: np.ndarray, utilites_observees_rangs: np.ndarray, niveaux: int, iterations: int = 50) -> np.ndarray:
    """Utilités partielles par maximum de vraisemblance du logit ordonné (« exploded logit », Beggs, Cardell &
    Hausman 1981) : un classement est une suite de choix du meilleur profil parmi les restants. Estimateur
    cohérent quand la perturbation des utilités suit une loi de Gumbel. `utilites_observees_rangs` :
    rangs (répondants × profils), n = meilleur. Newton-Raphson, légère pénalité ridge pour la stabilité."""
    x = codage_effets(plan, niveaux)[:, 1:]  # la constante ne s'identifie pas dans un choix
    k = x.shape[1]
    ordres = np.argsort(-utilites_observees_rangs, axis=1, kind="stable")  # profils du meilleur au pire
    xs = x[ordres]  # (R, P, K)
    beta = np.zeros(k)
    for _ in range(iterations):
        grad = -1e-3 * beta
        hess = -1e-3 * np.eye(k)
        us = xs @ beta  # (R, P)
        for etape in range(xs.shape[1] - 1):
            reste = us[:, etape:]
            e = np.exp(reste - reste.max(axis=1, keepdims=True))
            p = e / e.sum(axis=1, keepdims=True)  # (R, P − etape)
            xr = xs[:, etape:, :]
            moy = np.einsum("rp,rpk->rk", p, xr)
            grad += (xs[:, etape, :] - moy).sum(axis=0)
            hess -= np.einsum("rp,rpk,rpl->kl", p, xr, xr) - moy.T @ moy
        pas = np.linalg.solve(hess, grad)
        beta -= pas
        if np.abs(pas).max() < 1e-8:
            break
    pw = np.zeros((plan.shape[1], niveaux))
    pw[:, 1:] = beta.reshape(plan.shape[1], niveaux - 1)
    return pw
