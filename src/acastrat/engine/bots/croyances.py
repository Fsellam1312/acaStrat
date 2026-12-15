"""M12 §4.1 — Perception : croyances lissées, tirées du seul ensemble d'information 𝓘_{f,t}.

Chaque mesure d'une étude achetée met à jour la croyance par lissage exponentiel :
B_t = (1 − η_L) B_{t−1} + η_L x̂_t ; une grandeur non mesurée en t garde sa valeur et est marquée périmée.
Les données publiques (prix, caractéristiques, ventes et parts des marques) sont lues telles quelles.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Callable, Hashable, Iterable, Mapping
from typing import Any

from ..vues import ReglesPubliques, VueEquipe

Serie = list[tuple[int, float]]


def lisser(serie: Iterable[tuple[int, float]], eta: float) -> float | None:
    """Lissage exponentiel d'une série (période, mesure) ; la première mesure initialise la croyance."""
    croyance = None
    for _p, x in sorted(serie, key=lambda e: e[0]):
        croyance = x if croyance is None else (1.0 - eta) * croyance + eta * x
    return croyance


def pente(points: Iterable[tuple[float, float]]) -> float:
    """Pente des moindres carrés ; 0 avec moins de deux points distincts."""
    pts = list(points)
    if len(pts) < 2:
        return 0.0
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    if sxx <= 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in pts) / sxx


def transformation(forme: str) -> tuple[Callable[[float], float], Callable[[float], float]]:
    """Forme f_k publiée d'un attribut (manuel) et son inverse."""
    if forme == "logarithmique":
        return math.log, math.exp
    if forme == "racine":
        return math.sqrt, lambda y: max(y, 0.0) ** 2
    return (lambda x: x), (lambda y: y)


@dataclasses.dataclass(frozen=True)
class Croyances:
    """Croyances d'une entreprise sur un marché en fin de période t."""

    marche: str
    periode: int
    segments: tuple[str, ...]
    attributs: tuple[str, ...]
    # données publiques de la période t
    prix: Mapping[str, float]  # marque -> prix conseillé
    prix_precedent: Mapping[str, float]  # marque -> prix en t−1 (marques présentes en t−1)
    physique: Mapping[str, Mapping[str, float]]  # marque -> attribut -> valeur physique
    entreprise_de: Mapping[str, str]
    ventes: Mapping[str, float]  # marque -> sièges vendus (public)
    valeur: Mapping[str, float]  # marque -> ventes en valeur (public)
    parts_publiques: Mapping[int, Mapping[str, float]]  # période -> marque -> part en volume
    lancements: tuple[str, ...]  # marques lancées en t
    # croyances issues des études (None : jamais mesuré)
    ideaux: Mapping[str, Mapping[str, float]]
    tendances: Mapping[str, Mapping[str, float]]  # dérive estimée des idéaux par période
    importances: Mapping[str, Mapping[str, float]]  # poids normalisés (somme 1) par segment
    source_importances: str  # "declarees" (E5), "conjointe" (E7) ou "aucune"
    perceptions: Mapping[str, Mapping[str, float]]
    regression: Mapping[str, tuple[float, float]]  # attribut -> (a, b) : perception ≈ a + b f_k(x)
    tailles: Mapping[str, float]  # segment -> sièges achetés (catégorie)
    parts: Mapping[str, Mapping[str, float]]  # segment -> marque -> part en volume
    notoriete: Mapping[str, Mapping[str, float]]  # marque -> segment -> notoriété assistée
    habitudes_canaux: Mapping[str, Mapping[str, float]]  # segment -> canal -> part des achats
    habitudes_medias: Mapping[str, Mapping[str, float]]  # segment -> catégorie média -> taux de contact
    croissance: float  # croissance annuelle estimée du marché (E14)
    croissance_segments: Mapping[str, float]
    pub_concurrents: Mapping[str, Serie]  # marque -> [(période, budget estimé)] (E8)
    conjointe: Mapping[str, Mapping[str, list[tuple[float, float]]]]  # segment -> attribut (ou prix) -> niveaux
    effets_pub: Mapping[str, Mapping[str, float]]  # marque -> indicateur -> variation (E12, dernière mesure)
    perimees: frozenset[str]  # grandeurs dont la dernière mesure date d'avant t

    def poids(self, segment: str) -> dict[str, float]:
        """Importances du segment ; uniformes si inconnues."""
        imp = self.importances.get(segment)
        if imp:
            return dict(imp)
        return {k: 1.0 / len(self.attributs) for k in self.attributs}

    def perception_predite(self, regles: ReglesPubliques, attribut: str, x: float) -> float:
        """Perception attendue d'une valeur physique (régression E5, sinon échelle linéaire du manuel)."""
        f, _ = transformation(self._forme(regles, attribut))
        if attribut in self.regression:
            a, b = self.regression[attribut]
            return min(7.0, max(1.0, a + b * f(x)))
        bas, haut = self._plage(regles, attribut)
        return 1.0 + 6.0 * (f(x) - f(bas)) / (f(haut) - f(bas))

    def physique_pour(self, regles: ReglesPubliques, attribut: str, cible: float) -> float:
        """Valeur physique dont la perception attendue est `cible` (bornée à la plage du manuel)."""
        f, finv = transformation(self._forme(regles, attribut))
        bas, haut = self._plage(regles, attribut)
        if attribut in self.regression:
            a, b = self.regression[attribut]
            y = (cible - a) / b
        else:
            y = f(bas) + (cible - 1.0) / 6.0 * (f(haut) - f(bas))
        return min(haut, max(bas, finv(y)))

    def _forme(self, regles: ReglesPubliques, attribut: str) -> str:
        return regles.monde["marches"][self.marche]["attributs"][attribut].get("f_k", "lineaire")

    def _plage(self, regles: ReglesPubliques, attribut: str) -> tuple[float, float]:
        bas, haut = regles.monde["marches"][self.marche]["attributs"][attribut]["plage"]
        return float(bas), float(haut)


def _lignes(vue: VueEquipe, type_etude: str, marche: str, tableau: str) -> list[tuple[int, Mapping[str, Any]]]:
    return [(e["periode"], ligne) for e in vue.etudes_de_type(type_etude, marche) for ligne in e["tableaux"].get(tableau, [])]


def _series(lignes: Iterable[tuple[int, Mapping[str, Any]]], cle: Callable[[Mapping[str, Any]], Hashable],
            champ: str) -> dict[Hashable, Serie]:
    series: dict[Hashable, Serie] = {}
    for p, l in lignes:
        v = l.get(champ)
        if v is None:
            continue
        series.setdefault(cle(l), []).append((p, float(v)))
    return series


def _lisser_tout(series: Mapping[Hashable, Serie], eta: float) -> dict[Hashable, float]:
    return {k: v for k, s in series.items() if (v := lisser(s, eta)) is not None}


def _imbriquer(plat: Mapping[tuple[str, str], float]) -> dict[str, dict[str, float]]:
    sortie: dict[str, dict[str, float]] = {}
    for (a, b), v in sorted(plat.items()):
        sortie.setdefault(a, {})[b] = v
    return sortie


def _derniere(vue: VueEquipe, type_etude: str, marche: str) -> Mapping[str, Any] | None:
    etudes = vue.etudes_de_type(type_etude, marche)
    return etudes[-1] if etudes else None


def _regression(vue: VueEquipe, regles: ReglesPubliques, marche: str, attributs: Iterable[str]) -> dict[str, tuple[float, float]]:
    """Perception ≈ a + b f_k(x), par attribut, sur le tableau physique/perception de la dernière E5."""
    e5 = _derniere(vue, "E5", marche)
    if e5 is None:
        return {}
    sortie = {}
    for k in attributs:
        f, _ = transformation(regles.monde["marches"][marche]["attributs"][k].get("f_k", "lineaire"))
        pts = [(f(float(l["valeur_physique"])), float(l["perception"])) for l in e5["tableaux"]["physique_perception"]
               if l["attribut"] == k and l["valeur_physique"] > 0]
        b = pente(pts)
        if len(pts) >= 3 and b > 0.05:
            mx = sum(x for x, _ in pts) / len(pts)
            my = sum(y for _, y in pts) / len(pts)
            sortie[k] = (my - b * mx, b)
    return sortie


def _croissance(vue: VueEquipe, marche: str, segments: Iterable[str]) -> tuple[float, dict[str, float]]:
    """Croissance annuelle entre les horizons t+1 et t+5 de la dernière prévision E14."""
    e14 = _derniere(vue, "E14", marche)
    if e14 is None:
        return 0.0, {}
    par: dict[str, dict[str, float]] = {}
    for l in e14["tableaux"]["prevision"]:
        par.setdefault(l["segment"], {})[l["horizon"]] = float(l["acheteurs_potentiels"])

    def g(h: Mapping[str, float]) -> float:
        a, b = h.get("t+1", 0.0), h.get("t+5", 0.0)
        return (b / a) ** 0.25 - 1.0 if a > 0 and b > 0 else 0.0

    return g(par.get("total", {})), {s: g(par[s]) for s in segments if s in par}


def percevoir(vue: VueEquipe, regles: ReglesPubliques, marche: str, eta: float, source_importances: str = "declarees") -> Croyances:
    """Croyances sur `marche` à partir de 𝓘_{f,t}. `source_importances` : « declarees » (E5) ou « conjointe » (E7, si achetée)."""
    t = vue.periode
    monde = regles.monde["marches"][marche]
    segments = tuple(monde["segments"])
    attributs = tuple(monde["attributs"])

    def marques_publiques(p: int) -> list[Mapping[str, Any]]:
        return list(vue.actualites[p]["marches"].get(marche, {}).get("marques", []))

    actuelles = marques_publiques(t)
    precedentes = {m["marque"]: m for m in marques_publiques(t - 1)} if t > 0 else {}
    perimees: set[str] = set()

    def suivre(nom: str, type_etude: str) -> None:
        derniere = _derniere(vue, type_etude, marche)
        if derniere is None or derniere["periode"] < t:
            perimees.add(nom)

    # E5 : idéaux, perceptions, importances déclarées, dérive
    ideaux = _imbriquer(_lisser_tout(_series(_lignes(vue, "E5", marche, "ideaux"), lambda l: (l["segment"], l["attribut"]), "moyenne"), eta))
    perceptions = _imbriquer(_lisser_tout(_series(_lignes(vue, "E5", marche, "perceptions"), lambda l: (l["marque"], l["attribut"]), "moyenne"), eta))
    declarees = _imbriquer(_lisser_tout(_series(_lignes(vue, "E5", marche, "importances_declarees"), lambda l: (l["segment"], l["attribut"]), "moyenne"), eta))
    suivre("ideaux", "E5")
    tendances: dict[str, dict[str, float]] = {}
    e5 = _derniere(vue, "E5", marche)
    if e5 is not None:
        evolution: dict[tuple[str, str], list[tuple[float, float]]] = {}
        for l in e5["tableaux"]["evolution_ideaux"]:
            evolution.setdefault((l["segment"], l["attribut"]), []).append((float(l["periode"]), float(l["moyenne"])))
        tendances = _imbriquer({k: pente(v) for k, v in evolution.items()})

    importances: dict[str, dict[str, float]] = {}
    source = "aucune"
    e7 = _derniere(vue, "E7", marche) if source_importances == "conjointe" else None
    if e7 is not None:
        brutes = _imbriquer({(l["segment"], l["attribut"]): float(l["importance"]) for l in e7["tableaux"]["importances"]
                             if l["attribut"] != "prix"})
        source = "conjointe"
        for s, imp in brutes.items():
            # attributs non testés par la conjointe : importance déclarée relative, ramenée au plus faible testé
            plancher = min(imp.values()) if imp else 0.0
            complet = {k: imp.get(k, 0.5 * plancher) for k in attributs}
            tot = sum(complet.values())
            importances[s] = {k: v / tot for k, v in complet.items()} if tot > 0 else {}
    elif declarees:
        source = "declarees"
        for s, imp in declarees.items():
            brut = {k: max(0.0, (imp.get(k, 1.0) - 1.0) / 9.0) for k in attributs}
            tot = sum(brut.values())
            importances[s] = {k: v / tot for k, v in brut.items()} if tot > 0 else {}

    # E2 : tailles de segments et parts en volume
    tailles = {k: v for k, v in _lisser_tout(_series(_lignes(vue, "E2", marche, "ventes_categorie"), lambda l: l["segment"], "sieges"), eta).items()}
    parts = _imbriquer(_lisser_tout(_series(_lignes(vue, "E2", marche, "parts_volume"), lambda l: (l["segment"], l["marque"]), "p"), eta))
    suivre("parts", "E2")
    # E1 : notoriété, habitudes d'achat
    notoriete = _imbriquer(_lisser_tout(_series(_lignes(vue, "E1", marche, "notoriete"), lambda l: (l["marque"], l["segment"]), "assistee"), eta))
    habitudes = _imbriquer(_lisser_tout(_series(_lignes(vue, "E1", marche, "habitudes_achat"), lambda l: (l["segment"], l["canal"]), "p"), eta))
    suivre("notoriete", "E1")
    # E10 : habitudes médias
    medias = _imbriquer(_lisser_tout(_series(_lignes(vue, "E10", marche, "habitudes_medias"), lambda l: (l["segment"], l["categorie"]), "p"), eta))
    # E8 : budgets publicitaires concurrents (somme sur les segments, par période)
    pub: dict[str, dict[int, float]] = {}
    for p, l in _lignes(vue, "E8", marche, "budgets"):
        pub.setdefault(l["marque"], {})
        pub[l["marque"]][p] = pub[l["marque"]].get(p, 0.0) + float(l["budget"])
    # E7 : utilités par niveau (dernière mesure)
    conjointe: dict[str, dict[str, list[tuple[float, float]]]] = {}
    e7_derniere = _derniere(vue, "E7", marche)
    if e7_derniere is not None:
        for l in e7_derniere["tableaux"]["utilites"]:
            conjointe.setdefault(l["segment"], {}).setdefault(l["attribut"], []).append((float(l["valeur_niveau"]), float(l["utilite"])))
        for s in conjointe.values():
            for niveaux in s.values():
                niveaux.sort()
    # E12 : effets de l'expérimentation publicitaire (dernière mesure)
    effets: dict[str, dict[str, float]] = {}
    e12 = _derniere(vue, "E12", marche)
    if e12 is not None:
        for l in e12["tableaux"]["effets"]:
            effets.setdefault(l["marque"], {})[l["indicateur"]] = float(l["variation"])

    croissance, croissance_segments = _croissance(vue, marche, segments)
    parts_publiques = {p: {m["marque"]: float(m["part_volume"]) for m in marques_publiques(p)} for p in range(t + 1)}
    return Croyances(
        marche=marche,
        periode=t,
        segments=segments,
        attributs=attributs,
        prix={m["marque"]: float(m["prix"]) for m in actuelles if m.get("prix") is not None},
        prix_precedent={b: float(m["prix"]) for b, m in precedentes.items() if m.get("prix") is not None},
        physique={m["marque"]: {k: float(v) for k, v in m["attributs"].items()} for m in actuelles},
        entreprise_de={m["marque"]: m["entreprise"] for m in actuelles},
        ventes={m["marque"]: float(m["sieges"]) for m in actuelles},
        valeur={m["marque"]: float(m["valeur"]) for m in actuelles},
        parts_publiques=parts_publiques,
        lancements=tuple(m["marque"] for m in actuelles if m.get("nouvelle")),
        ideaux=ideaux,
        tendances=tendances,
        importances=importances,
        source_importances=source,
        perceptions=perceptions,
        regression=_regression(vue, regles, marche, attributs),
        tailles=tailles,
        parts=parts,
        notoriete=notoriete,
        habitudes_canaux=habitudes,
        habitudes_medias=medias,
        croissance=croissance,
        croissance_segments=croissance_segments,
        pub_concurrents={b: sorted(v.items()) for b, v in pub.items()},
        conjointe=conjointe,
        effets_pub=effets,
        perimees=frozenset(perimees),
    )
