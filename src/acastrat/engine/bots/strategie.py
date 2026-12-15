"""M12 §4.2–4.3 — Diagnostic et stratégie : segment cible et position visée de chaque marque, menaces.

Tout est calculé à partir des croyances (`croyances.py`) et des données publiques : aucun accès au moteur.
"""

from __future__ import annotations

import dataclasses
import itertools
import math
from collections.abc import Mapping, Sequence
from typing import Any

from ..vues import ReglesPubliques
from .croyances import Croyances, transformation

ARCHETYPES = ("defenseur", "prospecteur", "suiveur", "volume", "specialiste", "reactif")
NIVEAUX = ("facile", "normal", "expert")
NOMS_ARCHETYPES = {"defenseur": "Défenseur", "prospecteur": "Prospecteur", "suiveur": "Suiveur", "volume": "Volume",
                   "specialiste": "Spécialiste", "reactif": "Réactif"}
NOMS_NIVEAUX = {"facile": "Facile", "normal": "Normal", "expert": "Expert"}


def taille(cr: Croyances, s: str) -> float:
    return float(cr.tailles.get(s, 0.0)) if cr.tailles else 1.0


def segment_principal(cr: Croyances, marque: str) -> str | None:
    """Segment où la marque vend le plus (parts du panel × taille du segment)."""
    scores = {s: cr.parts.get(s, {}).get(marque, 0.0) * max(taille(cr, s), 1e-9) for s in cr.segments}
    if not scores or max(scores.values()) <= 0:
        return None
    return max(sorted(scores), key=lambda s: scores[s])


def leader(cr: Croyances, entreprise: str) -> str | None:
    """Marque concurrente la plus forte en valeur (données publiques)."""
    concurrentes = [b for b in sorted(cr.valeur) if cr.entreprise_de.get(b) != entreprise]
    return max(concurrentes, key=lambda b: cr.valeur[b]) if concurrentes else None


def prix_reference(cr: Croyances, segment: str, entreprise: str | None = None) -> float:
    """Prix moyen payé sur le segment chez les concurrents de `entreprise` : prix publics pondérés par les parts
    du panel ; à défaut, moyenne du marché. Exclure ses propres marques évite qu'un bot se prenne pour référence."""
    parts = cr.parts.get(segment, {})
    prix = {b: p for b, p in cr.prix.items() if entreprise is None or cr.entreprise_de.get(b) != entreprise}
    num = sum(parts.get(b, 0.0) * p for b, p in prix.items())
    den = sum(parts.get(b, 0.0) for b in prix)
    if den > 0:
        return num / den
    return prix_moyen(cr, entreprise)


def prix_moyen(cr: Croyances, entreprise: str | None = None) -> float:
    """Prix moyen du marché pondéré par les ventes publiques (hors marques de `entreprise`)."""
    prix = {b: p for b, p in cr.prix.items() if entreprise is None or cr.entreprise_de.get(b) != entreprise} or dict(cr.prix)
    den = sum(cr.ventes.get(b, 0.0) for b in prix)
    if den > 0:
        return sum(cr.ventes.get(b, 0.0) * p for b, p in prix.items()) / den
    return sum(prix.values()) / len(prix) if prix else 0.0




def poids_segments(cr: Croyances, regles: ReglesPubliques, archetype: str, entreprise: str) -> tuple[dict[str, float], float]:
    """Attrait de chaque segment pour l'archétype, et exposant φ de l'ancrage sur la présence actuelle."""
    params = regles.groupe("m12.archetypes")[archetype]
    tailles = {s: max(taille(cr, s), 0.0) for s in cr.segments}
    if archetype == "defenseur":
        return tailles, 1.0
    if archetype == "prospecteur":
        return {s: v * (1.0 + cr.croissance_segments.get(s, 0.0)) ** 4 for s, v in tailles.items()}, 0.5
    if archetype == "suiveur":
        lead = leader(cr, entreprise)
        cible = segment_principal(cr, lead) if lead else None
        return {s: v * (3.0 if s == cible else 1.0) for s, v in tailles.items()}, 0.5
    cibles = set(params.get("cibles", {}).get(cr.marche, []))
    if cibles:
        bonus = float(params.get("attrait_cibles", 2.5))
        return {s: v * (bonus if s in cibles else 1.0) for s, v in tailles.items()}, 0.5
    return tailles, 1.0


def assigner(cr: Croyances, marques: Sequence[str], poids: Mapping[str, float], phi: float) -> dict[str, str]:
    """Segments cibles distincts pour les marques (règle de portefeuille) : maximise Σ poids(s) · présence(b, s)^φ."""
    segments = [s for s in cr.segments if poids.get(s, 0.0) > 0] or list(cr.segments)

    def score(b: str, s: str) -> float:
        return poids.get(s, 0.0) * (cr.parts.get(s, {}).get(b, 0.0) + 0.02) ** phi

    if len(marques) <= len(segments):
        choix = max(itertools.permutations(segments, len(marques)),
                    key=lambda perm: (sum(score(b, s) for b, s in zip(marques, perm, strict=True)), perm))
        return dict(zip(marques, choix, strict=True))
    return {b: max(segments, key=lambda s: (score(b, s), s)) for b in marques}


@dataclasses.dataclass(frozen=True)
class Cible:
    """Stratégie d'une marque : segment visé, position visée (perceptions 1–7) et spécification physique visée."""

    marque: str
    segment: str
    position: Mapping[str, float] | None  # None : idéaux inconnus
    specification: Mapping[str, float] | None  # valeurs physiques visées (R&D)
    ecart: float | None  # écart entre la perception attendue du produit et la position visée
    imitee: str | None = None  # Suiveur : marque imitée


def _distance(cr: Croyances, poids: Mapping[str, float], a: Mapping[str, float], b: Mapping[str, float]) -> float:
    return math.sqrt(sum(poids.get(k, 0.0) * (a[k] - b[k]) ** 2 for k in cr.attributs if k in a and k in b))


def arrondir_physique(regles: ReglesPubliques, marche: str, attribut: str, x: float) -> float:
    d = regles.monde["marches"][marche]["attributs"][attribut]
    bas, haut = (float(v) for v in d["plage"])
    pas = 1.0 if d.get("f_k", "lineaire") != "lineaire" or haut - bas > 20 else 0.5
    return min(haut, max(bas, round(x / pas) * pas))


def cible_de_marque(cr: Croyances, regles: ReglesPubliques, archetype: str, marque: str, segment: str, anticipation: float,
                    entreprise: str) -> Cible:
    """Position visée : idéal estimé du segment + τ × dérive estimée, avec l'inflexion de l'archétype (§4.4)."""
    attributs = regles.monde["marches"][cr.marche]["attributs"]
    ideal = cr.ideaux.get(segment)
    if not ideal or any(k not in ideal for k in cr.attributs):
        return Cible(marque, segment, None, None, None)
    position = {}
    for k in cr.attributs:
        q = ideal[k] + anticipation * cr.tendances.get(segment, {}).get(k, 0.0)
        if archetype == "volume" and attributs[k].get("intensite_calcul") in ("forte", "infrastructure"):
            q -= 0.5  # coût de base minimal : en retrait sur les attributs coûteux en calcul
        if archetype == "specialiste" and attributs[k].get("regulable"):
            q += 0.5  # sécurité et conformité au-dessus des attentes
        position[k] = min(7.0, max(1.0, q))
    imitee = None
    if archetype == "suiveur":
        lead = leader(cr, entreprise)
        if lead and segment_principal(cr, lead) == segment and lead in cr.physique:
            imitee = lead
    if imitee:
        # copie différenciée : caractéristiques du leader, améliorées sur l'attribut le plus important du segment
        spec = dict(cr.physique[imitee])
        poids = cr.poids(segment)
        k_star = max(sorted(poids), key=lambda k: poids[k])
        f, finv = transformation(attributs[k_star].get("f_k", "lineaire"))
        bas, haut = (float(v) for v in attributs[k_star]["plage"])
        spec[k_star] = min(haut, finv(f(spec[k_star]) + 0.15 * (f(haut) - f(bas))))
    else:
        spec = {k: cr.physique_pour(regles, k, position[k]) for k in cr.attributs}
    spec = {k: arrondir_physique(regles, cr.marche, k, v) for k, v in spec.items()}
    actuelle = cr.physique.get(marque)
    ecart = None
    if actuelle:
        attendue = {k: cr.perception_predite(regles, k, actuelle[k]) for k in cr.attributs}
        visee = {k: cr.perception_predite(regles, k, spec[k]) for k in cr.attributs} if imitee else position
        ecart = _distance(cr, cr.poids(segment), attendue, visee)
    return Cible(marque, segment, position, spec, ecart, imitee)


def distance_caracteristiques(regles: ReglesPubliques, marche: str, a: Mapping[str, float], b: Mapping[str, float]) -> float:
    """Distance moyenne normalisée entre deux spécifications physiques (formes f_k du manuel)."""
    attributs = regles.monde["marches"][marche]["attributs"]
    total = 0.0
    for k, d in attributs.items():
        f, _ = transformation(d.get("f_k", "lineaire"))
        bas, haut = (float(v) for v in d["plage"])
        total += ((f(a[k]) - f(b[k])) / (f(haut) - f(bas))) ** 2
    return math.sqrt(total / len(attributs))


def menaces(cr: Croyances, regles: ReglesPubliques, entreprise: str, marque: str, segment: str) -> list[dict[str, Any]]:
    """Menaces observables sur la marque (§4.2) : baisse de prix, lancement proche, hausse de publicité."""
    sortie = []
    seuil_prix = float(regles.valeur("m12.seuil_menace_prix"))
    seuil_lancement = float(regles.valeur("m12.seuil_menace_lancement"))
    seuil_pub = float(regles.valeur("m12.seuil_menace_pub"))
    for c in sorted(cr.prix):
        if cr.entreprise_de.get(c) == entreprise:
            continue
        meme_segment = segment_principal(cr, c) == segment
        if meme_segment and c in cr.prix_precedent and cr.prix_precedent[c] > 0:
            delta = cr.prix[c] / cr.prix_precedent[c] - 1.0
            if delta <= -seuil_prix:
                sortie.append({"type": "prix", "concurrent": c, "variation": delta})
        if c in cr.lancements and marque in cr.physique and c in cr.physique:
            d = distance_caracteristiques(regles, cr.marche, cr.physique[c], cr.physique[marque])
            if d < seuil_lancement:
                sortie.append({"type": "lancement", "concurrent": c, "distance": d})
        serie = cr.pub_concurrents.get(c, [])
        if meme_segment and len(serie) >= 2 and serie[-2][1] > 0 and serie[-1][0] == cr.periode:
            hausse = serie[-1][1] / serie[-2][1] - 1.0
            if hausse >= seuil_pub:
                sortie.append({"type": "publicite", "concurrent": c, "variation": hausse})
    return sortie


# ----------------------------------------------------------------------------------------
# §4.7 Reprise d'une équipe par un bot : archétype le plus proche
# ----------------------------------------------------------------------------------------
def deduire_archetype(vue: Any, regles: ReglesPubliques) -> str:
    """Archétype dont le prix relatif visé est le plus proche du prix relatif moyen pratiqué par l'équipe
    (prix de ses marques / prix moyen du marché pondéré par les ventes, données publiques de 𝓘). Le Réactif,
    réservé au débriefing, n'est jamais proposé."""
    f = vue.entreprise
    relatifs = []
    for p in range(1, vue.periode + 1):
        for marche in vue.actualites[p]["marches"].values():
            marques = [m for m in marche["marques"] if m.get("prix")]
            concurrentes = [m for m in marques if m["entreprise"] != f]
            tot = sum(m["sieges"] for m in concurrentes)
            if tot <= 0:
                continue
            moyen = sum(m["sieges"] * m["prix"] for m in concurrentes) / tot
            relatifs += [m["prix"] / moyen for m in marques if m["entreprise"] == f]
    if not relatifs:
        return "defenseur"
    r = sum(relatifs) / len(relatifs)
    centres = {a: sum(v["prix_relatif"]) / 2.0 for a, v in regles.groupe("m12.archetypes").items() if a != "reactif"}
    return min(sorted(centres), key=lambda a: abs(centres[a] - r))
