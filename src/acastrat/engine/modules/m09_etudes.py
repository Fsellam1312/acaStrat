"""M09 — Études de marché et asymétrie d'information (`M09-etudes-de-marche.md`).

Chaque étude est une **procédure statistique** sur la population simulée : des répondants sont
tirés parmi les archétypes de M01, leurs réponses sont produites par le modèle, avec une erreur
de réponse et, le cas échéant, un biais méthodologique voulu. Les résultats sont des estimations
(proportions avec intervalle de Wilson, moyennes avec erreur type, valeurs bruitées) ; seuls les
champs déclarés exacts reprennent une valeur du moteur.

Les études sont **syndiquées** : le résultat d'une étude (type, marché, période) ne dépend que de
l'état et du flux de graines `etudes:<type>:<marché>` de la période. Deux acheteurs voient les mêmes
chiffres ; acheter ou non ne change rien au marché. M09 n'écrit rien dans l'état : les études
sont calculées à la demande à partir de l'historique de la partie (étape 12 du pipeline, sans effet).

Toute sortie respecte le schéma `SCHEMAS` (type -> tableau -> colonne -> nature de l'estimateur) :
un champ non déclaré est refusé (§7).
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from ..decisions.schema import _degeler
from ..erreurs import ErreurPipeline
from ..etat import DecisionsAppliquees, figer
from ..graines import Graines
from ..monnaie import multiplier
from ..population import tirer_population
from ..registre import Registre
from . import m09_statistiques as st
from .communs import attributs_du_marche, par_segment, segments_du_marche
from .m01_choix import (
    Offre,
    archetypes,
    canaux,
    donnees_depuis_etat,
    ecart_attributs,
    ecart_prix,
    fidelite_remappee,
    parametres_segment,
    preparer_segment,
    probabilites,
    remises,
    utilites,
)
from .m02_perceptions import (
    campagne_depuis_mix,
    coherence,
    coordonnees,
    f_k,
    prix_de_reference_carte,
    qualite_message,
    saturations,
)
from .m03_communication import DIGITAL, medias
from .m04_distribution import CANAUX_A_COUVERTURE, CANAUX_ETP
from .m05_demande import croissance
from .m06_rd import ACHEVE

# ----------------------------------------------------------------------------------------
# Natures des champs publiés (§7) et schémas des études
# ----------------------------------------------------------------------------------------
CLE = "cle"  # identifiant (marque, segment, canal, attribut, période…)
EFFECTIF = "effectif"  # taille d'échantillon
PROPORTION = "proportion"  # proportion estimée sur l'échantillon
IC = "ic"  # intervalle de confiance à 95 % (Wilson), [bas, haut]
MOYENNE = "moyenne"  # moyenne estimée
ERREUR_TYPE = "erreur_type"
ESTIMATION = "estimation"  # valeur réelle × erreur de mesure, ou estimateur documenté (MDS, conjointe…)
EXACT = "exact"  # déclaré exact (public par conception ou rapport annuel)

NATURES = frozenset({CLE, EFFECTIF, PROPORTION, IC, MOYENNE, ERREUR_TYPE, ESTIMATION, EXACT})

NOMS = {
    "E1": "Enquête consommateurs",
    "E2": "Panel consommateurs",
    "E3": "Étude funnel",
    "E4": "Panel distributeurs",
    "E5": "Échelles sémantiques",
    "E6": "Carte perceptuelle (MDS)",
    "E7": "Analyse conjointe",
    "E8": "Veille publicitaire concurrentielle",
    "E9": "Veille commerciale concurrentielle",
    "E10": "Reporting médias",
    "E11": "Benchmark de l'industrie",
    "E12": "Expérimentation publicitaire",
    "E13": "Expérimentation force commerciale",
    "E14": "Prévision de marché",
}

_P = {"p": PROPORTION, "ic": IC}
SCHEMAS: Mapping[str, Mapping[str, Mapping[str, str]]] = {
    "E1": {
        "notoriete": {"marque": CLE, "segment": CLE, "n": EFFECTIF, "assistee": PROPORTION, "assistee_ic": IC,
                      "spontanee": PROPORTION, "spontanee_ic": IC},
        "intentions": {"marque": CLE, "segment": CLE, "n": EFFECTIF, **_P},
        "habitudes_achat": {"segment": CLE, "canal": CLE, "n": EFFECTIF, **_P},
    },
    "E2": {
        "parts_volume": {"marque": CLE, "segment": CLE, "n": EFFECTIF, **_P},
        "ventes_categorie": {"segment": CLE, "n": EFFECTIF, "part": PROPORTION, "part_ic": IC, "sieges": ESTIMATION,
                             "sieges_ic": IC},
        "reachat": {"marque": CLE, "n": EFFECTIF, **_P},
    },
    "E3": {
        "funnel": {"marque": CLE, "segment": CLE, "etape": CLE, "n": EFFECTIF, **_P},
    },
    "E4": {
        "couverture": {"marque": CLE, "canal": CLE, "n": EFFECTIF, **_P},
        "ventes_canal": {"marque": CLE, "canal": CLE, "sieges": ESTIMATION, "part_canal": ESTIMATION},
        "taille_canaux": {"canal": CLE, "entites": EXACT},
    },
    "E5": {
        "perceptions": {"marque": CLE, "attribut": CLE, "n": EFFECTIF, "moyenne": MOYENNE, "erreur_type": ERREUR_TYPE},
        "ideaux": {"segment": CLE, "attribut": CLE, "n": EFFECTIF, "moyenne": MOYENNE, "erreur_type": ERREUR_TYPE},
        "importances_declarees": {"segment": CLE, "attribut": CLE, "n": EFFECTIF, "moyenne": MOYENNE,
                                  "erreur_type": ERREUR_TYPE},
        "evolution_ideaux": {"periode": CLE, "segment": CLE, "attribut": CLE, "moyenne": MOYENNE},
        "physique_perception": {"marque": CLE, "attribut": CLE, "valeur_physique": EXACT, "perception": MOYENNE},
    },
    "E6": {
        "marques": {"marque": CLE, "axe": CLE, "coordonnee": ESTIMATION},
        "ideaux": {"segment": CLE, "axe": CLE, "coordonnee": ESTIMATION},
        "influence": {"attribut": CLE, "axe": CLE, "correlation": ESTIMATION},
        "qualite": {"n": EFFECTIF, "stress": ESTIMATION},
    },
    "E7": {
        "utilites": {"segment": CLE, "attribut": CLE, "niveau": CLE, "valeur_niveau": EXACT, "utilite": ESTIMATION},
        "importances": {"segment": CLE, "attribut": CLE, "n": EFFECTIF, "importance": ESTIMATION},
    },
    "E8": {
        "budgets": {"entreprise": CLE, "marque": CLE, "segment": CLE, "budget": ESTIMATION},
        "objectifs": {"marque": CLE, "dimension": CLE, "cible": EXACT},
        "qualite_message": {"marque": CLE, "categorie": ESTIMATION},
    },
    "E9": {
        "effectifs": {"entreprise": CLE, "marque": CLE, "canal": CLE, "etp": ESTIMATION},
        "digital": {"entreprise": CLE, "marque": CLE, "poste": CLE, "budget": ESTIMATION},
    },
    "E10": {
        "habitudes_medias": {"segment": CLE, "categorie": CLE, "n": EFFECTIF, **_P},
        "part_de_voix": {"segment": CLE, "categorie": CLE, "marque": CLE, "part": ESTIMATION},
        "romi": {"marque": CLE, "categorie": CLE, "depense": EXACT, "contribution_attribuee": ESTIMATION,
                 "romi": ESTIMATION},
    },
    "E11": {
        "benchmark": {"entreprise": CLE, "poste": CLE, "valeur": EXACT},
    },
    "E12": {
        "effets": {"marque": CLE, "indicateur": CLE, "variation": ESTIMATION},
    },
    "E13": {
        "effets": {"marque": CLE, "indicateur": CLE, "variation": ESTIMATION},
    },
    "E14": {
        "prevision": {"segment": CLE, "horizon": CLE, "acheteurs_potentiels": ESTIMATION},
    },
}

# Tableaux dont les lignes ne sont livrées qu'au propriétaire de la marque (la vue d'équipe filtre).
PAR_ACHETEUR = frozenset({("E10", "romi"), ("E12", "effets"), ("E13", "effets")})
GRATUITES_PERIODE_0 = ("E1", "E2", "E4", "E14")


@dataclasses.dataclass(frozen=True)
class Historique:
    """Ce qu'il faut pour produire les études d'une partie : états 0..t et contexte de simulation."""

    scenario: Any
    registre: Registre
    graines: Graines
    etats: Sequence[Any]
    actions_console: Mapping[int, Sequence[Any]] = dataclasses.field(default_factory=dict)
    # Cache facultatif des études et des terrains d'une même partie. Valide tant que les états 0..t déjà
    # calculés ne changent pas (une partie qui avance) : une étude de la période t ne lit que les états ≤ t.
    cache: dict[Any, Any] | None = dataclasses.field(default=None, compare=False, repr=False)


def flux(type_etude: str, marche: str, renforce: bool = False, suffixe: str = "") -> str:
    nom = f"etudes:{type_etude}:{marche}"
    if renforce:
        nom += ":renforce"
    return nom + (f":{suffixe}" if suffixe else "")


def taille_echantillon(registre: Registre, type_etude: str, renforce: bool) -> int:
    n = int(registre.valeur("m09.echantillons")[type_etude])
    return n * int(registre.valeur("m09.echantillon_renforce")["taille"]) if renforce else n


def _sigma(registre: Registre, question: str, mu: float) -> float:
    """Erreur de réponse : plus forte pour les segments peu informés (σ / √μ_s)."""
    return float(registre.valeur("m09.sigma_reponse")[question]) / math.sqrt(mu)


# ----------------------------------------------------------------------------------------
# Terrain d'enquête : la population simulée d'un marché pendant une période
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class SegmentTerrain:
    nom: str
    population: float  # M_s
    potentiel: float  # P_s
    a: Any  # Archetypes
    p: Any  # ParametresSegment
    offre: Any  # Offre
    prob: np.ndarray  # (N, J, B, C)
    prob0: np.ndarray  # (N, J, C)
    h: np.ndarray  # (N, J) fidélité de la période précédente
    intentions: np.ndarray  # (N, B + 1) : colonne 0 = aucune marque (avant capacité)
    utilites: np.ndarray  # (N, J, B)
    utilite0: np.ndarray  # (J,)


@dataclasses.dataclass(frozen=True)
class Terrain:
    marche: str
    periode: int
    marques: tuple[str, ...]
    attributs: tuple[str, ...]
    canaux: tuple[str, ...]
    segments: tuple[SegmentTerrain, ...]
    service: np.ndarray  # (B,) taux de service κ_b = ventes / demande
    ventes: np.ndarray  # (B, S, C) sièges vendus

    def segment(self, nom: str) -> SegmentTerrain:
        return next(s for s in self.segments if s.nom == nom)


def construire_terrain(h: Historique, periode: int, marche: str) -> Terrain | None:
    """Population d'archétypes et probabilités de choix (M01) du marché en période t ; None si le marché est vide."""
    if h.cache is None:
        return _construire_terrain(h, periode, marche)
    cle = ("terrain", periode, marche)
    if cle not in h.cache:
        h.cache[cle] = _construire_terrain(h, periode, marche)
    return h.cache[cle]


def _construire_terrain(h: Historique, periode: int, marche: str) -> Terrain | None:
    etat = h.etats[periode]
    prec = h.etats[periode - 1] if periode > 0 else etat
    d = donnees_depuis_etat(etat, h.registre, h.graines)
    if periode > 0:
        d = dataclasses.replace(d, ecart_promesse=prec.sous_etat("perceptions").ecart_promesse)
    marques = tuple(d.marques_par_marche.get(marche, ()))
    if not marques:
        return None
    noms_canaux = tuple(canaux(h.registre))
    segments = []
    fid_prec = prec.sous_etat("marche").fidelite
    for s in segments_du_marche(h.registre, marche):
        if d.potentiel.get(s, 0.0) <= 0.0 or s not in d.v0:
            continue
        a, offre, p = preparer_segment(d, marche, s, d.v0[s])
        prob, prob0 = probabilites(a, offre, p)
        hh = fidelite_remappee(fid_prec.get(s), marques, a.ideaux.shape[0])
        intentions = np.empty((hh.shape[0], len(marques) + 1))
        intentions[:, 1:] = np.einsum("nj,njbc,c->nb", hh, prob, p.preferences_canaux)
        intentions[:, 0] = np.einsum("nj,njc,c->n", hh, prob0, p.preferences_canaux)
        intentions /= intentions.sum(axis=1, keepdims=True)
        v, v0 = utilites(a, offre, p)
        segments.append(SegmentTerrain(s, float(etat.sous_etat("demande").population[s]), float(d.potentiel[s]),
                                       a, p, offre, prob, prob0, hh, intentions, v, v0))
    if not segments:
        return None
    m = etat.sous_etat("marche")
    ventes = np.array([[[m.ventes[b].get(s.nom, {}).get(c, 0.0) for c in noms_canaux] for s in segments] for b in marques])
    demande = np.array([sum(v for sd in m.demande[b].values() for v in sd.values()) for b in marques])
    service = np.where(demande > 0, ventes.sum(axis=(1, 2)) / np.where(demande > 0, demande, 1.0), 1.0)
    return Terrain(marche, periode, marques, tuple(attributs_du_marche(h.registre, marche)), noms_canaux,
                   tuple(segments), np.minimum(service, 1.0), ventes)


def terrain_des_besoins(h: Historique, periode: int, marche: str) -> Terrain | None:
    """Terrain d'un marché **sans marque** (Codeq avant les lancements) : seuls les besoins des segments
    (idéaux, importances) sont observables, ce qui suffit à l'étude E5 (journal D28). Aucune perception,
    aucune intention : il n'y a rien à percevoir ni à acheter."""
    if h.cache is not None and ("besoins", periode, marche) in h.cache:
        return h.cache[("besoins", periode, marche)]
    reg = h.registre
    etat = h.etats[periode]
    env, demande = etat.sous_etat("env"), etat.sous_etat("demande")
    attributs = tuple(attributs_du_marche(reg, marche))
    nk, nc = len(attributs), len(canaux(reg))
    segments = []
    for s in segments_du_marche(reg, marche):
        population = float(demande.population.get(s, 0.0))
        if population <= 0.0:
            continue
        p = parametres_segment(reg, env, marche, s, 0.0, {"activation": False})
        pop = tirer_population(h.graines, marche, s, int(reg.valeur("m01.n_archetypes")), nk)
        vide = Offre(marques=(), perceptions=np.zeros((0, nk)), prix_effectif=np.zeros(0), notoriete=np.zeros(0),
                     couverture=np.zeros((0, nc)), activation=np.zeros(0), inertie=np.zeros(0))
        segments.append(SegmentTerrain(s, population, 0.0, archetypes(pop, p), p, vide, np.zeros(0), np.zeros(0),
                                       np.zeros(0), np.zeros(0), np.zeros(0), np.zeros(0)))
    terrain = Terrain(marche, periode, (), attributs, tuple(canaux(reg)), tuple(segments), np.zeros(0),
                      np.zeros((0, len(segments), nc))) if segments else None
    if h.cache is not None:
        h.cache[("besoins", periode, marche)] = terrain
    return terrain


def tirer_repondants(rng: np.random.Generator, n: int, poids: Sequence[float]) -> np.ndarray:
    """Nombre de répondants par segment, tiré selon les poids (multinomiale)."""
    p = np.asarray(poids, dtype=float)
    return rng.multinomial(n, p / p.sum())


def _categorielle(rng: np.random.Generator, probabilites_lignes: np.ndarray) -> np.ndarray:
    """Un tirage catégoriel par ligne."""
    cumul = np.cumsum(probabilites_lignes, axis=1)
    u = rng.random(probabilites_lignes.shape[0]) * cumul[:, -1]
    return (u[:, None] > cumul).sum(axis=1)


def _ligne_prop(succes: int, n: int, **cles: Any) -> dict[str, Any]:
    p, bas, haut = st.wilson(int(succes), int(n))
    return {**cles, "n": int(n), "p": p, "ic": [bas, haut]}


# ----------------------------------------------------------------------------------------
# E1 — Enquête consommateurs
# ----------------------------------------------------------------------------------------
def _e1(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list]:
    nu = float(h.registre.valeur("m03.nu_spontanee"))
    nb = len(t.marques)
    effectifs = tirer_repondants(rng, n, [s.population for s in t.segments])
    notoriete, intentions, habitudes = [], [], []
    tot_a = np.zeros(nb, int)
    tot_s = np.zeros(nb, int)
    tot_choix = np.zeros(nb + 1, int)
    for s, ns in zip(t.segments, effectifs):
        arch = rng.integers(0, s.a.ideaux.shape[0], ns)
        a = s.offre.notoriete
        assistee = rng.random((ns, nb)) < a[None, :]
        spontanee = rng.random((ns, nb)) < (a**nu)[None, :]
        choix = _categorielle(rng, s.intentions[arch]) if ns else np.zeros(0, int)
        canal = rng.choice(len(t.canaux), size=ns, p=s.p.preferences_canaux)
        tot_a += assistee.sum(axis=0)
        tot_s += spontanee.sum(axis=0)
        compte = np.bincount(choix, minlength=nb + 1)
        tot_choix += compte
        for i, b in enumerate(t.marques):
            ligne = _ligne_prop(assistee[:, i].sum(), ns, marque=b, segment=s.nom)
            p2, b2, h2 = st.wilson(int(spontanee[:, i].sum()), int(ns))
            notoriete.append({"marque": b, "segment": s.nom, "n": int(ns), "assistee": ligne["p"], "assistee_ic": ligne["ic"],
                              "spontanee": p2, "spontanee_ic": [b2, h2]})
            intentions.append(_ligne_prop(compte[i + 1], compte[1:].sum(), marque=b, segment=s.nom))
        cc = np.bincount(canal, minlength=len(t.canaux))
        habitudes += [_ligne_prop(cc[k], ns, segment=s.nom, canal=c) for k, c in enumerate(t.canaux)]
    for i, b in enumerate(t.marques):
        pa, ba, ha = st.wilson(int(tot_a[i]), n)
        ps, bs, hs = st.wilson(int(tot_s[i]), n)
        notoriete.append({"marque": b, "segment": "total", "n": n, "assistee": pa, "assistee_ic": [ba, ha],
                          "spontanee": ps, "spontanee_ic": [bs, hs]})
        intentions.append(_ligne_prop(tot_choix[i + 1], tot_choix[1:].sum(), marque=b, segment="total"))
    return {"notoriete": notoriete, "intentions": intentions, "habitudes_achat": habitudes}


def verites_e1(t: Terrain, nu: float) -> dict[str, dict[tuple[str, str], float]]:
    """Vraies valeurs estimées par E1 (console, tests) : notoriété et intentions par (marque, segment|total)."""
    w = np.array([s.population for s in t.segments])
    w = w / w.sum()
    assistee, spontanee, intentions = {}, {}, {}
    moy_int = np.zeros(len(t.marques) + 1)
    for s, ws in zip(t.segments, w):
        a = s.offre.notoriete
        pint = s.intentions.mean(axis=0)
        moy_int += ws * pint
        for i, b in enumerate(t.marques):
            assistee[(b, s.nom)] = float(a[i])
            spontanee[(b, s.nom)] = float(a[i] ** nu)
            intentions[(b, s.nom)] = float(pint[i + 1] / pint[1:].sum())
    for i, b in enumerate(t.marques):
        assistee[(b, "total")] = float(sum(ws * s.offre.notoriete[i] for s, ws in zip(t.segments, w)))
        spontanee[(b, "total")] = float(sum(ws * s.offre.notoriete[i] ** nu for s, ws in zip(t.segments, w)))
        intentions[(b, "total")] = float(moy_int[i + 1] / moy_int[1:].sum())
    return {"assistee": assistee, "spontanee": spontanee, "intentions": intentions}


# ----------------------------------------------------------------------------------------
# E2 — Panel consommateurs
# ----------------------------------------------------------------------------------------
def _probabilite_reachat(t: Terrain, s: SegmentTerrain) -> np.ndarray:
    """(N, B) : probabilité qu'un client de b l'an passé rachète b, servi (κ_b)."""
    idx = np.arange(len(t.marques))
    propre = np.einsum("nbc,c->nb", s.prob[:, idx + 1, idx, :], s.p.preferences_canaux)
    return propre * t.service[None, :]


def _e2(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list]:
    nb, ns = len(t.marques), len(t.segments)
    cellules = t.ventes.sum(axis=2)  # (B, S)
    total = float(cellules.sum())
    parts, categorie, reachat = [], [], []
    if total > 0:
        comptes = rng.multinomial(n, (cellules / total).ravel()).reshape(nb, ns)
        for k, s in enumerate(t.segments):
            n_s = int(comptes[:, k].sum())
            parts += [_ligne_prop(comptes[i, k], n_s, marque=b, segment=s.nom) for i, b in enumerate(t.marques)]
            p, bas, haut = st.wilson(n_s, n)
            categorie.append({"segment": s.nom, "n": n, "part": p, "part_ic": [bas, haut], "sieges": p * total,
                              "sieges_ic": [bas * total, haut * total]})
        parts += [_ligne_prop(comptes[i].sum(), n, marque=b, segment="total") for i, b in enumerate(t.marques)]
    # Seconde vague : clients de l'an passé (fidélité H), puis réachat cette année.
    poids, reachats = [], []
    for s in t.segments:
        poids.append(s.potentiel / s.h.shape[0] * s.h[:, 1:])  # (N, B)
        reachats.append(_probabilite_reachat(t, s))
    poids_tot = np.concatenate(poids).ravel()
    if poids_tot.sum() > 0:
        tirage = rng.multinomial(n, poids_tot / poids_tot.sum())
        r = np.concatenate(reachats).ravel()
        succes = rng.binomial(tirage, r)
        par_marque_n = tirage.reshape(-1, nb).sum(axis=0)
        par_marque_s = succes.reshape(-1, nb).sum(axis=0)
        reachat = [_ligne_prop(par_marque_s[i], par_marque_n[i], marque=b) for i, b in enumerate(t.marques)]
    return {"parts_volume": parts, "ventes_categorie": categorie, "reachat": reachat}


def verites_e2(t: Terrain) -> dict[str, dict[str, float]]:
    nb = len(t.marques)
    cellules = t.ventes.sum(axis=2)
    num, den = np.zeros(nb), np.zeros(nb)
    for s in t.segments:
        w = s.potentiel / s.h.shape[0] * s.h[:, 1:]
        num += (w * _probabilite_reachat(t, s)).sum(axis=0)
        den += w.sum(axis=0)
    return {
        "parts": {b: float(cellules[i].sum() / cellules.sum()) for i, b in enumerate(t.marques)},
        "reachat": {b: float(num[i] / den[i]) if den[i] > 0 else 0.0 for i, b in enumerate(t.marques)},
    }


# ----------------------------------------------------------------------------------------
# E3 — Étude funnel
# ----------------------------------------------------------------------------------------
ETAPES_FUNNEL = ("notoriete", "consideration", "preference", "intention", "achat", "fidelite", "recommandation")


def _e3(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list]:
    etat = h.etats[t.periode]
    promesse = etat.sous_etat("perceptions").ecart_promesse
    vartheta = float(h.registre.valeur("m01.theta_deception"))
    nb = len(t.marques)
    effectifs = tirer_repondants(rng, n, [s.population for s in t.segments])
    totaux = {e: np.zeros(nb, int) for e in ETAPES_FUNNEL}
    lignes = []
    g = np.array([float(promesse.get(b, 0.0)) for b in t.marques])
    for s, ns in zip(t.segments, effectifs):
        arch = rng.integers(0, s.a.ideaux.shape[0], ns)
        canal = rng.choice(len(t.canaux), size=ns, p=s.p.preferences_canaux)
        j = _categorielle(rng, s.h[arch]) if ns else np.zeros(0, int)
        ancien = (j[:, None] == np.arange(1, nb + 1)[None, :])
        connue = ancien | (rng.random((ns, nb)) < s.offre.notoriete[None, :])
        dispo = rng.random((ns, nb)) < s.offre.couverture[:, canal].T
        abordable = s.offre.prix_effectif[None, :] <= s.a.prix_reserve[arch][:, None]
        consideree = connue & dispo & abordable
        u = s.p.mu * s.utilites[arch, j]  # (ns, B)
        u_masque = np.where(consideree, u, -np.inf)
        meilleure = np.argmax(u_masque, axis=1)
        preferee = consideree & (np.arange(nb)[None, :] == meilleure[:, None]) & consideree.any(axis=1)[:, None]
        u0 = s.p.mu * s.utilite0[j]
        m = np.maximum(u0, np.where(consideree.any(axis=1), u_masque.max(axis=1), u0))
        e = np.where(consideree, np.exp(u - m[:, None]), 0.0)
        probs = np.column_stack([np.exp(u0 - m), e])
        choix = _categorielle(rng, probs) if ns else np.zeros(0, int)
        intention = choix[:, None] == np.arange(1, nb + 1)[None, :]
        achat = intention & (rng.random((ns, nb)) < t.service[None, :])
        fidelite = achat & ancien
        v_nu = s.utilites[arch, 0]
        reco_p = 1.0 / (1.0 + np.exp(-s.p.mu * (v_nu - s.utilite0[0]))) * np.maximum(0.0, 1.0 - vartheta * g)[None, :]
        recommandation = achat & (rng.random((ns, nb)) < reco_p)
        etapes = dict(zip(ETAPES_FUNNEL, (connue, consideree, preferee, intention, achat, fidelite, recommandation)))
        for i, b in enumerate(t.marques):
            for nom, x in etapes.items():
                c = int(x[:, i].sum())
                totaux[nom][i] += c
                lignes.append(_ligne_prop(c, ns, marque=b, segment=s.nom, etape=nom))
    for i, b in enumerate(t.marques):
        for nom in ETAPES_FUNNEL:
            lignes.append(_ligne_prop(totaux[nom][i], n, marque=b, segment="total", etape=nom))
    return {"funnel": lignes}


# ----------------------------------------------------------------------------------------
# E4 — Panel distributeurs
# ----------------------------------------------------------------------------------------
def _e4(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list]:
    etat = h.etats[t.periode]
    cov = etat.sous_etat("distribution").couverture
    sigma = float(h.registre.valeur("m09.sigma_audit_ventes"))
    couverture = []
    for b in t.marques:
        for c in CANAUX_A_COUVERTURE:
            if c in cov.get(b, {}):
                couverture.append(_ligne_prop(rng.binomial(n, float(cov[b][c])), n, marque=b, canal=c))
    ventes = []
    for i, b in enumerate(t.marques):
        mesure = t.ventes[i].sum(axis=0) * st.bruit_lognormal(rng, sigma, len(t.canaux))
        tot = float(mesure.sum())
        ventes += [{"marque": b, "canal": c, "sieges": float(mesure[k]), "part_canal": float(mesure[k] / tot) if tot > 0 else 0.0}
                   for k, c in enumerate(t.canaux)]
    tailles = [{"canal": c, "entites": d.get("entites")} for c, d in sorted(h.registre.groupe("m04.canaux").items())]
    return {"couverture": couverture, "ventes_canal": ventes, "taille_canaux": tailles}


# ----------------------------------------------------------------------------------------
# E5 — Échelles sémantiques
# ----------------------------------------------------------------------------------------
def importance_declaree(omega: np.ndarray, bruit: np.ndarray, biais: np.ndarray) -> np.ndarray:
    """Échelle 1–10 : 1 + 9 (1 − e^{−ω}) + erreur + biais de désirabilité sociale, arrondie et bornée."""
    return np.clip(np.rint(1.0 + 9.0 * (1.0 - np.exp(-omega)) + bruit + biais), 1.0, 10.0)


def _attributs_regulables(registre: Registre, marche: str) -> set[str]:
    return {k for k, d in registre.monde["marches"][marche]["attributs"].items() if d.get("regulable")}


def _e5_coeur(h: Historique, t: Terrain, rng: np.random.Generator, n: int, biais_sd: float | None = None) -> dict[str, Any]:
    reg = h.registre
    delta_sd = float(reg.valeur("m09.desirabilite_sociale")) if biais_sd is None else biais_sd
    regulables = _attributs_regulables(reg, t.marche)
    biais = np.array([delta_sd if k in regulables else 0.0 for k in t.attributs])
    nb, nk = len(t.marques), len(t.attributs)
    effectifs = tirer_repondants(rng, n, [s.population for s in t.segments])
    notes_marques: list[list[np.ndarray]] = [[] for _ in range(nb)]
    ideaux, importances = {}, {}
    for s, ns in zip(t.segments, effectifs):
        arch = rng.integers(0, s.a.ideaux.shape[0], ns)
        sig_q = _sigma(reg, "perception", s.p.mu)
        sig_z = _sigma(reg, "ideal", s.p.mu)
        sig_w = _sigma(reg, "importance", s.p.mu)
        connue = rng.random((ns, nb)) < s.offre.notoriete[None, :]
        notes = np.clip(np.rint(s.offre.perceptions[None, :, :] + sig_q * rng.standard_normal((ns, nb, nk))), 1, 7)
        for i in range(nb):
            notes_marques[i].append(notes[connue[:, i], i, :])
        ideaux[s.nom] = np.clip(np.rint(s.a.ideaux[arch] + sig_z * rng.standard_normal((ns, nk))), 1, 7)
        importances[s.nom] = importance_declaree(s.a.importances[arch], sig_w * rng.standard_normal((ns, nk)), biais[None, :])
    return {"notes": [np.concatenate(x) if x else np.zeros((0, nk)) for x in notes_marques], "ideaux": ideaux,
            "importances": importances}


def _e5(h: Historique, t: Terrain, rng: np.random.Generator, n: int, renforce: bool) -> dict[str, list]:
    c = _e5_coeur(h, t, rng, n)
    perceptions, physique = [], []
    marques = {m.id: m for m in h.etats[t.periode].sous_etat("portefeuille").marques}
    for i, b in enumerate(t.marques):
        for k, a in enumerate(t.attributs):
            moy, et = st.moyenne_et_erreur(c["notes"][i][:, k])
            perceptions.append({"marque": b, "attribut": a, "n": int(c["notes"][i].shape[0]), "moyenne": moy, "erreur_type": et})
            physique.append({"marque": b, "attribut": a, "valeur_physique": float(marques[b].attributs[a]), "perception": moy})
    ideaux, importances = [], []
    for s, z in c["ideaux"].items():
        for k, a in enumerate(t.attributs):
            moy, et = st.moyenne_et_erreur(z[:, k])
            ideaux.append({"segment": s, "attribut": a, "n": int(z.shape[0]), "moyenne": moy, "erreur_type": et})
            moy, et = st.moyenne_et_erreur(c["importances"][s][:, k])
            importances.append({"segment": s, "attribut": a, "n": int(z.shape[0]), "moyenne": moy, "erreur_type": et})
    evolution = []
    for p in range(max(0, t.periode - 2), t.periode + 1):
        if p == t.periode:
            lignes = ideaux
        else:
            tp = construire_terrain(h, p, t.marche) or terrain_des_besoins(h, p, t.marche)
            if tp is None:
                continue
            rng_p = h.graines.generateur(p, flux("E5", t.marche, renforce))
            cp = _e5_coeur(h, tp, rng_p, n)
            lignes = [{"segment": s, "attribut": a, "moyenne": float(z[:, k].mean()) if z.size else 0.0}
                      for s, z in cp["ideaux"].items() for k, a in enumerate(tp.attributs)]
        evolution += [{"periode": p, "segment": l["segment"], "attribut": l["attribut"], "moyenne": l["moyenne"]} for l in lignes]
    return {"perceptions": perceptions, "ideaux": ideaux, "importances_declarees": importances,
            "evolution_ideaux": evolution, "physique_perception": physique}


# ----------------------------------------------------------------------------------------
# E6 — Carte perceptuelle (MDS, Procrustes, property fitting)
# ----------------------------------------------------------------------------------------
def _e6(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list] | None:
    reg = h.registre
    params = reg.valeur("m09.mds")
    nb = len(t.marques)
    if nb < int(params["marques_min"]):
        return None
    echelle = int(params["echelle_dissimilarite"])
    etat = h.etats[t.periode]
    prix = {b: m["prix"] for d in etat.decisions_appliquees.values() for b, m in d.formulaires["mix"].items()}
    logp = np.array([math.log(prix[b]) for b in t.marques])
    # Espace perceptuel jugé par les répondants : axes de la carte (M02 §4.7) calculés sur les perceptions
    # réelles et les prix (les distances ne dépendent pas du prix de référence).
    L = saturations(reg, t.marche)
    axes = list(L)
    q_reelles = h.etats[t.periode].sous_etat("perceptions").perceptions
    espace = np.array([[coordonnees(L, q_reelles[b], prix[b], prix[t.marques[0]])[a] for a in axes] for b in t.marques])
    effectifs = tirer_repondants(rng, n, [s.population for s in t.segments])
    somme = np.zeros((nb, nb))
    poids = np.zeros((nb, nb))
    notes_perc: list[list[np.ndarray]] = [[] for _ in range(nb)]
    ideaux_s: dict[str, np.ndarray] = {}
    nk = len(t.attributs)
    for s, ns in zip(t.segments, effectifs):
        sig_d = _sigma(reg, "dissimilarite", s.p.mu)
        sig_q = _sigma(reg, "perception", s.p.mu)
        sig_z = _sigma(reg, "ideal", s.p.mu)
        arch = rng.integers(0, s.a.ideaux.shape[0], ns)
        connue = rng.random((ns, nb)) < s.offre.notoriete[None, :]
        notes = np.clip(np.rint(s.offre.perceptions[None, :, :] + sig_q * rng.standard_normal((ns, nb, nk))), 1, 7)
        for i in range(nb):
            notes_perc[i].append(notes[connue[:, i], i, :])
        ideaux_s[s.nom] = np.clip(np.rint(s.a.ideaux[arch] + sig_z * rng.standard_normal((ns, nk))), 1, 7)
        for r in range(ns):
            idx = np.flatnonzero(connue[r])
            if len(idx) < 2:
                continue
            d = np.sqrt(((espace[idx][:, None, :] - espace[idx][None, :, :]) ** 2).sum(axis=2))
            iu = np.triu_indices(len(idx), 1)
            # Échelle commune : 1 = identiques, `echelle` = écart d'une étendue de carte (20 points) ou plus.
            note = 1.0 + (echelle - 1) * d[iu] / 20.0 + sig_d * rng.standard_normal(len(iu[0]))
            ordinal = np.clip(np.rint(note), 1, echelle)
            a_, b_ = idx[iu[0]], idx[iu[1]]
            somme[a_, b_] += ordinal
            somme[b_, a_] += ordinal
            poids[a_, b_] += 1
            poids[b_, a_] += 1
    delta = np.where(poids > 0, somme / np.maximum(poids, 1), 0.0)
    w = (poids > 0).astype(float)
    np.fill_diagonal(w, 0.0)
    dims = int(params["dimensions"])
    # MDS métrique (échelle d'intervalles, 1 = identiques) : avec 4 à 10 marques en 3 dimensions, la version
    # non métrique atteint un stress nul pour des configurations très différentes (journal D26).
    x, stress = st.smacof(delta - 1.0, w * poids, dims, rng, int(params["initialisations"]), metrique=True)
    # Cible de la rotation : axes nommés calculés sur les perceptions et prix estimés (sans valeur interne).
    q_est = {b: {a: float(np.concatenate(notes_perc[i])[:, k].mean()) if sum(len(z) for z in notes_perc[i]) else 4.0
                 for k, a in enumerate(t.attributs)} for i, b in enumerate(t.marques)}
    prix_ref = math.exp(float(logp.mean()))
    cible = np.array([[coordonnees(L, q_est[b], prix[b], prix_ref)[a] for a in axes] for b in t.marques])
    xr = np.clip(st.procrustes(x[:, : len(axes)] if x.shape[1] >= len(axes) else x, cible), -10, 10)
    marques = [{"marque": b, "axe": a, "coordonnee": float(xr[i, j])} for i, b in enumerate(t.marques) for j, a in enumerate(axes)]
    ideaux = []
    for s, z in ideaux_s.items():
        if not z.size:
            continue
        moy = {a: float(z[:, k].mean()) for k, a in enumerate(t.attributs)}
        co = coordonnees(L, moy, prix_ref, prix_ref)
        ideaux += [{"segment": s, "axe": a, "coordonnee": co[a]} for a in axes]
    phys = {m.id: m.attributs for m in etat.sous_etat("portefeuille").marques}
    influence = []
    for a in t.attributs:
        xa = np.array([float(phys[b][a]) for b in t.marques])
        for j, ax in enumerate(axes):
            influence.append({"attribut": a, "axe": ax, "correlation": st.correlation(xa, xr[:, j])})
    return {"marques": marques, "ideaux": ideaux, "influence": influence, "qualite": [{"n": n, "stress": stress}]}


# ----------------------------------------------------------------------------------------
# E7 — Analyse conjointe
# ----------------------------------------------------------------------------------------
def plan_conjoint(h: Historique, t: Terrain) -> tuple[list[str], np.ndarray]:
    """Attributs testés (prix + 3 plus importants en moyenne sur le marché) et valeurs de leurs 4 niveaux."""
    reg = h.registre
    env = h.etats[t.periode].sous_etat("env")
    pop = {s.nom: s.population for s in t.segments}
    total = sum(pop.values())
    omega = {k: sum(pop[s] * env.importances[s][k] for s in pop) / total for k in t.attributs}
    top = sorted(t.attributs, key=lambda k: (-omega[k], k))[:3]
    niveaux = int(reg.valeur("m09.conjointe")["niveaux"])
    etat = h.etats[t.periode]
    prix = [m["prix"] for d in etat.decisions_appliquees.values() for b, m in d.formulaires["mix"].items() if b in t.marques]
    valeurs = [np.linspace(0.8 * min(prix), 1.2 * max(prix), niveaux)]
    for k in top:
        bas, haut = reg.monde["marches"][t.marche]["attributs"][k]["plage"]
        valeurs.append(np.linspace(bas, haut, niveaux))
    return ["prix", *top], np.array(valeurs)


def _utilites_profils(h: Historique, t: Terrain, s: SegmentTerrain, attributs: list[str], valeurs: np.ndarray,
                      plan: np.ndarray, arch: np.ndarray) -> np.ndarray:
    """Utilités (répondants × profils) de l'archétype : attributs perçus à leur valeur objective f_k(x)."""
    ks = [t.attributs.index(k) for k in attributs[1:]]
    nprof = plan.shape[0]
    perceptions = np.empty((nprof, len(ks)))
    for j, k in enumerate(attributs[1:]):
        perceptions[:, j] = [f_k(h.registre, t.marche, k, float(valeurs[j + 1][lv])) for lv in plan[:, j + 1]]
    prix = valeurs[0][plan[:, 0]] * float(s.p.preferences_canaux @ (1.0 - remises(h.registre)))
    d = ecart_attributs(s.a.ideaux[arch][:, ks], perceptions, s.p.lambdas[ks])
    u = -(s.a.importances[arch][:, ks][:, None, :] * d).sum(axis=2)
    u -= s.a.importance_prix[arch][:, None] * ecart_prix(prix, s.p)[None, :]
    return u


def _e7(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list]:
    attributs, valeurs = plan_conjoint(h, t)
    plan = st.plan_l16()[:, : len(attributs)]
    niveaux = valeurs.shape[1]
    effectifs = tirer_repondants(rng, n, [s.population for s in t.segments])
    utilites, importances = [], []
    for s, ns in zip(t.segments, effectifs):
        if ns < 2:
            continue
        arch = rng.integers(0, s.a.ideaux.shape[0], ns)
        u = s.p.mu * _utilites_profils(h, t, s, attributs, valeurs, plan, arch) + rng.gumbel(size=(ns, plan.shape[0]))
        pw = st.logit_ordonne(plan, st.rangs(u), niveaux)
        imp = st.importances_relatives(pw)
        etendue = float((pw.max(axis=1) - pw.min(axis=1)).sum()) or 1.0
        for j, a in enumerate(attributs):
            for lv in range(niveaux):
                utilites.append({"segment": s.nom, "attribut": a, "niveau": lv + 1, "valeur_niveau": float(valeurs[j][lv]),
                                 "utilite": float(100.0 * (pw[j, lv] - pw[j].min()) / etendue)})
            importances.append({"segment": s.nom, "attribut": a, "n": int(ns), "importance": float(imp[j])})
    return {"utilites": utilites, "importances": importances}


def verites_e7(h: Historique, t: Terrain) -> dict[str, list[float]]:
    """Importances réelles des attributs testés par segment (étendue des utilités moyennes par niveau)."""
    attributs, valeurs = plan_conjoint(h, t)
    plan = st.plan_l16()[:, : len(attributs)]
    sortie = {}
    for s in t.segments:
        arch = np.arange(s.a.ideaux.shape[0])
        u = _utilites_profils(h, t, s, attributs, valeurs, plan, arch).mean(axis=0)
        x = st.codage_effets(plan, valeurs.shape[1])
        beta, *_ = np.linalg.lstsq(x, u, rcond=None)
        pw = np.zeros((len(attributs), valeurs.shape[1]))
        pw[:, 1:] = beta[1:].reshape(len(attributs), -1)
        sortie[s.nom] = list(st.importances_relatives(pw))
    return sortie


# ----------------------------------------------------------------------------------------
# E8, E9 — Veilles concurrentielles
# ----------------------------------------------------------------------------------------
def _formulaires_par_marque(etat: Any) -> dict[str, tuple[str, Mapping[str, Any]]]:
    sortie = {}
    for f, d in sorted(etat.decisions_appliquees.items()):
        for b in d.formulaires["mix"]:
            sortie[b] = (f, d.formulaires)
    return sortie


def _e8(h: Historique, t: Terrain, rng: np.random.Generator) -> dict[str, list]:
    reg = h.registre
    etat = h.etats[t.periode]
    sigma = float(reg.valeur("m09.sigma_veille_pub"))
    env = etat.sous_etat("env")
    pop = etat.sous_etat("demande").population
    segments = [s for s in segments_du_marche(reg, t.marche) if s in pop]
    L = saturations(reg, t.marche)
    prix_ref = prix_de_reference_carte(env, pop, segments)
    axes_ideaux = {s: coordonnees(L, env.ideaux[s], env.prix_ideal[s], prix_ref) for s in segments}
    par_marque = _formulaires_par_marque(etat)
    budgets, objectifs, qualite = [], [], []
    for b in t.marques:
        f, form = par_marque[b]
        mix = form["mix"][b]
        for s, part in sorted(mix["pub"]["segments"].items()):
            budgets.append({"entreprise": f, "marque": b, "segment": s,
                            "budget": float(mix["pub"]["budget"] * part * st.bruit_lognormal(rng, sigma))})
        objectifs += [{"marque": b, "dimension": o["dimension"], "cible": float(o["cible"])} for o in mix["objectifs_perceptuels"]]
        campagne = campagne_depuis_mix(mix)
        qm = qualite_message(reg, campagne.part_recherche, coherence(reg, campagne, env.ideaux, axes_ideaux))
        bruite = qm + 0.1 * float(rng.standard_normal())
        qualite.append({"marque": b, "categorie": "faible" if bruite < 1 / 3 else ("moyenne" if bruite < 2 / 3 else "forte")})
    return {"budgets": budgets, "objectifs": objectifs, "qualite_message": qualite}


def _e9(h: Historique, t: Terrain, rng: np.random.Generator) -> dict[str, list]:
    reg = h.registre
    s_etp, s_dig = float(reg.valeur("m09.sigma_veille_etp")), float(reg.valeur("m09.sigma_veille_digital"))
    par_marque = _formulaires_par_marque(h.etats[t.periode])
    effectifs, digital = [], []
    for b in t.marques:
        f, form = par_marque[b]
        fc = form["force_commerciale"][b]
        for canal, cle in CANAUX_ETP.items():
            effectifs.append({"entreprise": f, "marque": b, "canal": canal, "etp": float(fc[cle] * st.bruit_lognormal(rng, s_etp))})
        for poste in ("budget_app", "budget_direct"):
            digital.append({"entreprise": f, "marque": b, "poste": poste, "budget": float(fc[poste] * st.bruit_lognormal(rng, s_dig))})
    return {"effectifs": effectifs, "digital": digital}


# ----------------------------------------------------------------------------------------
# E10 — Reporting médias (attribution au dernier contact)
# ----------------------------------------------------------------------------------------
def expositions_fraiches(h: Historique, periode: int, marque: str) -> dict[str, dict[str, float]]:
    """g_{b,s,c} de la période : S_t − λ_c S_{t−1} (période 0 : stock stationnaire × (1 − λ))."""
    meds = medias(h.registre)
    s_t = h.etats[periode].sous_etat("communication").adstock.get(marque, {})
    s_p = h.etats[periode - 1].sous_etat("communication").adstock.get(marque, {}) if periode > 0 else None
    sortie = {}
    for s, par_cat in s_t.items():
        sortie[s] = {}
        for c, m in meds.items():
            if s_p is None:
                sortie[s][c] = max(0.0, par_cat[c] * (1.0 - m.adstock))
            else:
                sortie[s][c] = max(0.0, par_cat[c] - m.adstock * s_p.get(s, {}).get(c, 0.0))
    return sortie


def poids_dernier_contact(registre: Registre, biais: float | None = None) -> dict[str, float]:
    """Poids d'attribution par catégorie : activation (poids de conversion) ; le digital payant, mieux tracé,
    est surpondéré de (1 + biais d'attribution)."""
    b = float(registre.valeur("m09.biais_attribution")) if biais is None else biais
    return {c: m.poids_conversion * (1.0 + b if c == DIGITAL else 1.0) for c, m in medias(registre).items()}


def attribution(registre: Registre, ventes_segment: Mapping[str, float], g: Mapping[str, Mapping[str, float]],
                biais: float | None = None) -> dict[str, float]:
    """Part de la contribution attribuée à chaque catégorie (somme 1, ou vide sans contact)."""
    w = poids_dernier_contact(registre, biais)
    parts = {c: 0.0 for c in w}
    total = 0.0
    for s, q in ventes_segment.items():
        den = sum(w[c] * g.get(s, {}).get(c, 0.0) for c in w)
        if den <= 0:
            continue
        for c in w:
            parts[c] += q * w[c] * g[s].get(c, 0.0) / den
        total += q
    return {c: v / total for c, v in parts.items()} if total > 0 else {}


def _e10(h: Historique, t: Terrain, rng: np.random.Generator, n: int) -> dict[str, list]:
    reg = h.registre
    etat = h.etats[t.periode]
    categories = list(reg.monde["categories_media"])
    effectifs = tirer_repondants(rng, n, [s.population for s in t.segments])
    habitudes = []
    for s, ns in zip(t.segments, effectifs):
        contacts = par_segment(reg, "m03.habitudes_medias", s.nom)
        for c in categories:
            p = 1.0 - math.exp(-float(contacts[c]))
            habitudes.append(_ligne_prop(rng.binomial(int(ns), p), ns, segment=s.nom, categorie=c))
    sigma = float(reg.valeur("m09.sigma_part_de_voix"))
    g = {b: expositions_fraiches(h, t.periode, b) for b in t.marques}
    voix = []
    for s in t.segments:
        for c in categories:
            brut = np.array([g[b].get(s.nom, {}).get(c, 0.0) for b in t.marques])
            if brut.sum() <= 0:
                continue
            mesure = brut * st.bruit_lognormal(rng, sigma, len(brut))
            voix += [{"segment": s.nom, "categorie": c, "marque": b, "part": float(mesure[i] / mesure.sum())}
                     for i, b in enumerate(t.marques)]
    romi = []
    finance = etat.sous_etat("finance")
    par_marque = _formulaires_par_marque(etat)
    for i, b in enumerate(t.marques):
        f, form = par_marque[b]
        compte = finance.comptes.get(f)
        if compte is None or b not in compte.par_marque:
            continue
        cavm = compte.par_marque[b]["contribution_avant_marketing"] / 100.0
        ventes_s = {s.nom: float(t.ventes[i, k].sum()) for k, s in enumerate(t.segments)}
        parts = attribution(reg, ventes_s, g[b])
        pub = form["mix"][b]["pub"]
        media = (1.0 - pub["part_recherche"]) * pub["budget"]
        for c in categories:
            depense = media * pub["medias"].get(c, 0.0)
            attribuee = cavm * parts.get(c, 0.0)
            romi.append({"marque": b, "categorie": c, "depense": depense, "contribution_attribuee": attribuee,
                         "romi": attribuee / depense if depense > 0 else None})
    return {"habitudes_medias": habitudes, "part_de_voix": voix, "romi": romi}


# ----------------------------------------------------------------------------------------
# E11 — Benchmark de l'industrie (données exactes, arrondies au millier d'euros)
# ----------------------------------------------------------------------------------------
def _arrondi_k(centimes: int) -> float:
    return float(round(centimes / 100_000) * 1000)


def _e11(h: Historique, periode: int) -> dict[str, list]:
    etat = h.etats[periode]
    finance = etat.sous_etat("finance")
    port = etat.sous_etat("portefeuille")
    capacite = etat.sous_etat("capacite")
    lignes = []
    for f in sorted(finance.chiffre_affaires):
        compte = finance.comptes.get(f)
        pm = list(compte.par_marque.values()) if compte else []
        div = compte.division if compte else {}

        def somme(cle: str, pm: list = pm) -> int:
            return sum(int(m.get(cle, 0)) for m in pm)

        postes = {
            "chiffre_affaires": int(finance.chiffre_affaires[f]),
            "cout_service": somme("cout_service"),
            "publicite": somme("publicite_media") + somme("recherche_publicitaire"),
            "force_commerciale": somme("force_commerciale"),
            "digital_commercial": somme("budget_app") + somme("budget_direct"),
            "etudes": int(div.get("etudes", 0)),
            "rd": int(div.get("rd", 0)),
            "contribution_nette": int(finance.contribution_nette[f]),
        }
        lignes += [{"entreprise": f, "poste": k, "valeur": _arrondi_k(v)} for k, v in postes.items()]
        acheves = sum(1 for p in port.projets if p.entreprise == f and p.statut == ACHEVE and (p.periode_achevement or 0) >= 1)
        parc = sum(float(l["capacite"]) for l in capacite.parc.get(f, ()))
        lignes += [{"entreprise": f, "poste": "projets_acheves", "valeur": float(acheves)},
                   {"entreprise": f, "poste": "capacite_parc_uc", "valeur": float(round(parc, -3))}]
    return {"benchmark": lignes}


# ----------------------------------------------------------------------------------------
# E12, E13 — Expérimentations (rejeu contrefactuel pur)
# ----------------------------------------------------------------------------------------
INDICATEURS_EXPERIMENTATION = ("notoriete", "part_volume", "contribution_apres_marketing")


def mesures_marque(h: Historique, etat: Any, marque: str) -> dict[str, float]:
    """Notoriété moyenne (pondérée par la population), part en volume du marché, contribution après marketing (€)."""
    port = etat.sous_etat("portefeuille")
    m = port.marque(marque)
    pop = etat.sous_etat("demande").population
    noto = etat.sous_etat("communication").notoriete.get(marque, {})
    segs = [s for s in noto if s in pop]
    tot_pop = sum(pop[s] for s in segs)
    ventes = etat.sous_etat("marche").ventes
    du_marche = [b.id for b in port.actives() if b.marche == m.marche]
    vol = {b: sum(v for sd in ventes.get(b, {}).values() for v in sd.values()) for b in du_marche}
    total = sum(vol.values())
    compte = etat.sous_etat("finance").comptes.get(m.entreprise)
    capm = compte.par_marque[marque]["contribution_apres_marketing"] / 100.0 if compte and marque in compte.par_marque else 0.0
    return {
        "notoriete": sum(pop[s] * noto[s] for s in segs) / tot_pop if tot_pop else 0.0,
        "part_volume": vol.get(marque, 0.0) / total if total else 0.0,
        "contribution_apres_marketing": capm,
    }


def effet_experimentation(h: Historique, periode: int, marque: str, levier: str) -> dict[str, float]:
    """Effet réel (sans erreur d'extrapolation) d'une hausse de Δ_E du levier sur la marque, en période t."""
    from ..rejeu import (  # import tardif : le rejeu dépend du pipeline
        decisions_reelles,
        rejouer,
    )

    reg = h.registre
    delta = float(reg.valeur("m09.delta_experimentation"))
    etat = h.etats[periode]
    proprietaire = etat.sous_etat("portefeuille").marque(marque).entreprise

    def modifier(appliquees: Mapping[str, Any]) -> Mapping[str, Any]:
        d = appliquees[proprietaire]
        form = _degeler(d.formulaires)
        lignes = list(d.engagements)
        if levier == "pub":
            form["mix"][marque]["pub"]["budget"] *= 1.0 + delta
            categories = ("media", "recherche_pub")
        else:
            fc = form["force_commerciale"][marque]
            for cle in CANAUX_ETP.values():
                fc[cle] = round(fc[cle] * (1.0 + delta))
            categories = ("force_commerciale",)
        lignes = [dataclasses.replace(l, montant=multiplier(l.montant, 1.0 + delta))
                  if l.marque == marque and l.categorie in categories else l for l in lignes]
        sortie = dict(appliquees)
        sortie[proprietaire] = DecisionsAppliquees(formulaires=figer(form), engagements=tuple(lignes))
        return sortie

    contre = rejouer(h.etats[periode - 1], decisions_reelles(etat), h.scenario, reg, h.graines,
                     h.actions_console.get(periode, ()), modificateur=modifier)
    avant, apres = mesures_marque(h, etat, marque), mesures_marque(h, contre, marque)
    return {k: apres[k] - avant[k] for k in INDICATEURS_EXPERIMENTATION}


def _experimentation(h: Historique, t: Terrain, type_etude: str, acheteur: str | None) -> dict[str, list] | None:
    if t.periode == 0:
        return None
    reg = h.registre
    sigma = float(reg.valeur("m09.sigma_extrapolation"))
    port = h.etats[t.periode].sous_etat("portefeuille")
    lignes = []
    for b in t.marques:
        if acheteur is not None and port.marque(b).entreprise != acheteur:
            continue
        vrai = effet_experimentation(h, t.periode, b, "pub" if type_etude == "E12" else "force_commerciale")
        rng = h.graines.generateur(t.periode, flux(type_etude, t.marche, suffixe=b))
        for k in INDICATEURS_EXPERIMENTATION:
            lignes.append({"marque": b, "indicateur": k, "variation": float(vrai[k] * st.bruit_lognormal(rng, sigma))})
    return {"effets": lignes}


# ----------------------------------------------------------------------------------------
# E14 — Prévision de marché
# ----------------------------------------------------------------------------------------
def projection(h: Historique, periode: int, marche: str, horizon: int) -> dict[str, float]:
    """Acheteurs potentiels par segment dans `horizon` périodes, à décisions et environnement figés (M05)."""
    reg = h.registre
    etat = h.etats[periode]
    env = etat.sous_etat("env")
    dem = etat.sous_etat("demande")
    com = etat.sous_etat("communication")
    port = etat.sous_etat("portefeuille")
    segments = [s for s in segments_du_marche(reg, marche) if s in dem.population]
    habitants = sum(dem.population[s] for s in segments)
    depense = sum(v for b, v in com.media_effectif.items() if (m := port.marque(b)) is not None and m.marche == marche)
    pression = depense / 100.0 / habitants if depense and habitants else 0.0
    return {s: dem.population[s] * (1.0 + croissance(reg, s, env, pression)) ** horizon * dem.eveil[s] for s in segments}


def biais_optimisme(h: Historique, periode: int, marche: str) -> float:
    """Biais d'optimisme de la prévision : nul sur un marché établi ; sur Codeq, b · (1 − éveil moyen)."""
    if h.registre.monde["marches"][marche]["statut_marche"] == "etabli":
        return 0.0
    dem = h.etats[periode].sous_etat("demande")
    segs = [s for s in segments_du_marche(h.registre, marche) if s in dem.population]
    eveil = sum(dem.eveil[s] for s in segs) / len(segs) if segs else 0.0
    return float(h.registre.valeur("m09.biais_optimisme_codeq")) * (1.0 - eveil)


def _e14(h: Historique, periode: int, marche: str, rng: np.random.Generator) -> dict[str, list]:
    sigmas = {1: 0.05, 5: 0.15}
    biais = biais_optimisme(h, periode, marche)
    lignes = []
    for horizon, sigma in sigmas.items():
        proj = projection(h, periode, marche, horizon)
        total = 0.0
        for s, v in proj.items():
            est = v * float(st.bruit_lognormal(rng, sigma)) * (1.0 + biais)
            total += est
            lignes.append({"segment": s, "horizon": f"t+{horizon}", "acheteurs_potentiels": est})
        lignes.append({"segment": "total", "horizon": f"t+{horizon}", "acheteurs_potentiels": total})
    return {"prevision": lignes}


# ----------------------------------------------------------------------------------------
# Point d'entrée
# ----------------------------------------------------------------------------------------
def etude(h: Historique, type_etude: str, marche: str, periode: int, renforce: bool = False,
          acheteur: str | None = None) -> dict[str, Any]:
    """Résultat de l'étude (type, marché, période). `acheteur` filtre les tableaux réservés au propriétaire
    des marques (ROMI, expérimentations) ; None : toutes les marques (console).

    Avec un cache (`Historique.cache`), une étude n'est calculée qu'une fois par partie : elle est syndiquée,
    seul le filtrage par acheteur diffère. Le résultat mis en cache ne doit pas être modifié."""
    if h.cache is None:
        return _etude(h, type_etude, marche, periode, renforce, acheteur)
    par_acheteur = type_etude in ("E12", "E13")
    cle = ("etude", type_etude, marche, periode, renforce, acheteur if par_acheteur else None)
    if cle not in h.cache:
        h.cache[cle] = _etude(h, type_etude, marche, periode, renforce, acheteur if par_acheteur else None)
    sortie = h.cache[cle]
    if type_etude == "E10" and acheteur is not None and not sortie["sans_objet"]:
        port = h.etats[periode].sous_etat("portefeuille")
        tableaux = dict(sortie["tableaux"])
        tableaux["romi"] = [l for l in tableaux["romi"] if port.marque(l["marque"]).entreprise == acheteur]
        sortie = {**sortie, "tableaux": tableaux}
    return sortie


def _etude(h: Historique, type_etude: str, marche: str, periode: int, renforce: bool, acheteur: str | None) -> dict[str, Any]:
    if type_etude not in SCHEMAS:
        raise ErreurPipeline(f"étude inconnue : {type_etude}")
    reg = h.registre
    entete = {"type": type_etude, "nom": NOMS[type_etude], "marche": marche, "periode": periode, "renforce": renforce}
    rng = h.graines.generateur(periode, flux(type_etude, marche, renforce))
    if type_etude == "E11":
        return {**entete, "sans_objet": False, "tableaux": _e11(h, periode)}
    if type_etude == "E14":
        return {**entete, "sans_objet": False, "tableaux": _e14(h, periode, marche, rng)}
    terrain = construire_terrain(h, periode, marche)
    if terrain is None and type_etude == "E5":
        terrain = terrain_des_besoins(h, periode, marche)
    if terrain is None:
        return {**entete, "sans_objet": True, "tableaux": {}}
    n = taille_echantillon(reg, type_etude, renforce) if type_etude in reg.valeur("m09.echantillons") else None
    if type_etude == "E4":
        n = int(reg.valeur("m09.echantillons")["E4_points_par_canal"])
    tableaux: dict[str, list] | None
    if type_etude == "E1":
        tableaux = _e1(h, terrain, rng, n)
    elif type_etude == "E2":
        tableaux = _e2(h, terrain, rng, n)
    elif type_etude == "E3":
        tableaux = _e3(h, terrain, rng, n)
    elif type_etude == "E4":
        tableaux = _e4(h, terrain, rng, n)
    elif type_etude == "E5":
        tableaux = _e5(h, terrain, rng, n, renforce)
    elif type_etude == "E6":
        tableaux = _e6(h, terrain, rng, n)
    elif type_etude == "E7":
        tableaux = _e7(h, terrain, rng, n)
    elif type_etude == "E8":
        tableaux = _e8(h, terrain, rng)
    elif type_etude == "E9":
        tableaux = _e9(h, terrain, rng)
    elif type_etude == "E10":
        tableaux = _e10(h, terrain, rng, n)
        if acheteur is not None:
            port = h.etats[periode].sous_etat("portefeuille")
            tableaux["romi"] = [l for l in tableaux["romi"] if port.marque(l["marque"]).entreprise == acheteur]
    else:
        tableaux = _experimentation(h, terrain, type_etude, acheteur)
    if tableaux is None:
        return {**entete, "sans_objet": True, "tableaux": {}}
    sortie = {**entete, "sans_objet": False, "tableaux": tableaux}
    if n is not None:
        sortie["n"] = n
    verifier_schema(sortie)
    return sortie


def verifier_schema(resultat: Mapping[str, Any]) -> None:
    """Refuse tout tableau ou champ non déclaré (§7)."""
    schema = SCHEMAS[resultat["type"]]
    for nom, lignes in resultat["tableaux"].items():
        if nom not in schema:
            raise ErreurPipeline(f"{resultat['type']} : tableau non déclaré « {nom} »")
        for ligne in lignes:
            inconnus = set(ligne) - set(schema[nom])
            if inconnus:
                raise ErreurPipeline(f"{resultat['type']}.{nom} : champ(s) non déclaré(s) {sorted(inconnus)}")


def etudes_commandees(etat: Any) -> dict[str, list[dict[str, Any]]]:
    """Entreprise -> études commandées et payées dans la période (après coupes)."""
    sortie = {}
    for f, d in sorted(etat.decisions_appliquees.items()):
        sortie[f] = [dict(e) for e in d.formulaires.get("etudes", ())]
    return sortie


def etudes_livrees(h: Historique, entreprise: str, periode: int) -> list[dict[str, Any]]:
    """Études livrées à l'entreprise en fin de période : commandes de la période, plus les études gratuites
    de la période 0 (E1, E2, E4, E14 sur chaque marché)."""
    if periode == 0:
        commandes = [{"type": e, "marche": m, "renforce": False} for m in sorted(h.registre.monde["marches"])
                     for e in GRATUITES_PERIODE_0]
    else:
        commandes = etudes_commandees(h.etats[periode]).get(entreprise, [])
    return [etude(h, c["type"], c["marche"], periode, bool(c.get("renforce")), acheteur=entreprise) for c in commandes]


__all__ = [
    "GRATUITES_PERIODE_0",
    "NATURES",
    "SCHEMAS",
    "Historique",
    "construire_terrain",
    "etude",
    "etudes_livrees",
]
