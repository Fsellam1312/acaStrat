"""M12 — Bots concurrents : chaîne de décision en 6 étapes (§4).

`decider(vue, regles, config)` ne reçoit que l'ensemble d'information 𝓘_{f,t} de l'entreprise (`VueEquipe`)
et les règles publiques du jeu (`ReglesPubliques`) : le bot ne peut ni lire l'état du moteur, ni savoir
quelles entreprises sont humaines. Il produit un jeu de décisions au format d'une équipe, son journal de
prévisions et un raisonnement structuré (console seulement).

1. Perception : croyances lissées (`croyances.py`).
2. Diagnostic : écarts de position, tendances, menaces (`strategie.py`).
3. Stratégie : segment cible et position visée par marque, selon l'archétype.
4. Tactique : valeurs visées d* par levier.
5. Lissage : d_t = d_{t−1} + κ_L (d* − d_{t−1}) + ε, puis mise en conformité (bornes, plancher de prix, budget).
6. Journal : prévisions avec intervalles et raisonnement.
"""

from __future__ import annotations

import dataclasses
import math
import zlib
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from ..vues import ReglesPubliques, VueEquipe
from .croyances import Croyances, percevoir, transformation
from .strategie import (
    ARCHETYPES,
    NIVEAUX,
    NOMS_ARCHETYPES,
    NOMS_NIVEAUX,
    Cible,
    assigner,
    cible_de_marque,
    menaces,
    poids_segments,
    prix_moyen,
    prix_reference,
    segment_principal,
)

CANAUX_ETP = {"grands_comptes": "etp_grands_comptes", "integrateurs": "etp_integrateurs"}


@dataclasses.dataclass(frozen=True)
class ConfigBot:
    """Paramètres d'une entreprise virtuelle (§3.2)."""

    archetype: str
    niveau: str = "normal"
    graine: int = 0

    def verifier(self, regles: ReglesPubliques) -> None:
        if self.archetype not in ARCHETYPES:
            raise ValueError(f"archétype inconnu : {self.archetype!r} ({', '.join(ARCHETYPES)})")
        if self.niveau not in NIVEAUX:
            raise ValueError(f"niveau inconnu : {self.niveau!r} ({', '.join(NIVEAUX)})")
        autorises = regles.groupe("m12.archetypes")[self.archetype].get("niveaux_autorises")
        if autorises and self.niveau not in autorises:
            raise ValueError(f"l'archétype {self.archetype} n'existe qu'aux niveaux {', '.join(autorises)}")

    @property
    def libelle(self) -> str:
        return f"{NOMS_ARCHETYPES[self.archetype]}/{NOMS_NIVEAUX[self.niveau]}"


@dataclasses.dataclass(frozen=True)
class DecisionBot:
    """Sortie d'un bot pour la période `periode` (§3.3)."""

    entreprise: str
    periode: int
    decisions: dict[str, Any]
    journal: dict[str, Any]
    raisonnement: tuple[str, ...]
    diagnostic: dict[str, Any]


# ----------------------------------------------------------------------------------------
# Outils
# ----------------------------------------------------------------------------------------
def generateur(config: ConfigBot, entreprise: str, periode: int) -> np.random.Generator:
    """Variabilité propre au bot : graine du bot, entreprise et période (aucun flux du moteur)."""
    return np.random.default_rng([config.graine, periode, zlib.crc32(entreprise.encode("utf-8"))])


def _fr(x: float, decimales: int = 2, signe: bool = False) -> str:
    """Nombre à la française : espace insécable fine des milliers, virgule décimale."""
    texte = f"{x:{'+' if signe else ''},.{decimales}f}"
    return texte.replace(",", "\u202f").replace(".", ",").replace("-", "−")


def _pct(x: float, decimales: int = 0, signe: bool = False) -> str:
    return f"{_fr(100.0 * x, decimales, signe)} %"


def _euros(x: float) -> str:
    return f"{_fr(x, 0)} €"


def _normaliser(d: Mapping[str, float]) -> dict[str, float]:
    """Répartition qui totalise exactement 1 (le dernier poste absorbe l'arrondi)."""
    positifs = {k: max(0.0, float(v)) for k, v in sorted(d.items()) if v > 0}
    tot = sum(positifs.values())
    if tot <= 0:
        return {}
    cles = list(positifs)
    sortie = {k: round(positifs[k] / tot, 6) for k in cles[:-1]}
    sortie[cles[-1]] = 1.0 - sum(sortie.values())
    if sortie[cles[-1]] < 0:  # arrondi défavorable : recalcul sans arrondi
        sortie = {k: v / tot for k, v in positifs.items()}
    return sortie


class _Session:
    """Contexte d'une décision : vue, règles, paramètres de niveau et d'archétype, raisonnement."""

    def __init__(self, vue: VueEquipe, regles: ReglesPubliques, config: ConfigBot):
        config.verifier(regles)
        self.vue, self.regles, self.config = vue, regles, config
        self.f = vue.entreprise
        self.t = vue.periode
        self.niveau = regles.groupe("m12.niveaux")[config.niveau]
        self.archetype = regles.groupe("m12.archetypes")[config.archetype]
        self.rapport = vue.rapports[self.t]
        self.actualites = vue.actualites[self.t]
        self.precedentes = dict(((self.rapport.get("decisions") or {}).get("formulaires")) or {})
        self.rng = generateur(config, self.f, self.t + 1)
        self.lignes: list[str] = []
        self.ipc = float(self.actualites["environnement"]["ipc_suivant"])
        self.facile = config.niveau == "facile"
        self.expert = config.niveau == "expert"

    def dire(self, levier: str, texte: str) -> None:
        self.lignes.append(f"[M12/{levier}/{self.config.libelle}] {texte}")

    def lisser(self, precedent: float, vise: float) -> float:
        """§4.5 : inertie κ_L et variabilité σ_L tirée de la graine du bot."""
        kappa = float(self.niveau["inertie_decision"])
        sigma = float(self.niveau["variabilite"])
        return precedent + kappa * (vise - precedent) + float(self.rng.normal(0.0, sigma * abs(vise)))

    # -- données de l'entreprise -----------------------------------------------------------
    def marques(self) -> dict[str, str]:
        """Marques actives de l'entreprise -> marché (données publiques de la période t)."""
        return {m["marque"]: marche for marche, d in sorted(self.actualites["marches"].items())
                for m in d["marques"] if m["entreprise"] == self.f}

    def budget(self) -> float:
        """Budget de la période t+1 (€) : budget publié, moins le principal des prêts dû en t+1."""
        budget = (self.rapport.get("budget_suivant") or 0) / 100.0
        for pret in self.rapport.get("prets") or []:
            for e in pret.get("echeancier", []):
                if e["periode"] == self.t + 1:
                    budget -= e["principal"] / 100.0
        return max(0.0, budget)

    def ventes(self, b: str) -> float:
        return float(sum((self.rapport.get("ventes_canal") or {}).get(b, {}).values()))

    def demande(self, b: str) -> float:
        return self.ventes(b) + float((self.rapport.get("ventes_perdues") or {}).get(b, 0.0))

    def facteur_net(self, b: str) -> float:
        """Prix net moyen / prix conseillé, pondéré par les ventes de la marque par canal."""
        canaux = self.regles.groupe("m04.canaux")
        vc = (self.rapport.get("ventes_canal") or {}).get(b, {})
        tot = sum(vc.values())
        if tot <= 0:
            return min((1 - c["remise"]) * (1 - c["frais_marge"]) for c in canaux.values())
        return sum(q * (1 - canaux[c]["remise"]) * (1 - canaux[c]["frais_marge"]) for c, q in vc.items()) / tot

    def plancher(self, b: str) -> float | None:
        """Prix minimal prudent (anti-dumping, M04 §4.5) : coût estimé de t+1 couvert dans le canal le moins
        rémunérateur ; la couverture par canal n'étant pas connue, tous les canaux comptent."""
        cout = ((self.rapport.get("capacite") or {}).get("cout_unitaire_estime") or {}).get(b)
        if cout is None:
            return None
        canaux = self.regles.groupe("m04.canaux")
        facteur = min((1 - c["remise"]) * (1 - c["frais_marge"]) for c in canaux.values())
        return 1.02 * float(cout) / facteur


# ----------------------------------------------------------------------------------------
# Étapes 2 et 3 : diagnostic et stratégie
# ----------------------------------------------------------------------------------------
def _cibles_reactif(s: _Session, cr: Croyances, marques: Sequence[str]) -> dict[str, str]:
    """Réactif : garde son segment, en change au hasard quand sa part baisse deux périodes de suite."""
    cibles = {b: segment_principal(cr, b) or cr.segments[0] for b in marques}
    for p in range(2, s.t + 1):
        for b in marques:
            parts = [cr.parts_publiques.get(q, {}).get(b) for q in (p - 2, p - 1, p)]
            if None not in parts and parts[2] < parts[1] < parts[0]:
                rng = np.random.default_rng([s.config.graine, p, zlib.crc32(f"{s.f}:{b}".encode())])
                autres = [x for x in cr.segments if x != cibles[b]]
                cibles[b] = autres[int(rng.integers(len(autres)))]
    return cibles


def strategie(s: _Session, cr: Croyances, marques: Sequence[str]) -> dict[str, Cible]:
    if s.config.archetype == "reactif":
        segments = _cibles_reactif(s, cr, marques)
    else:
        poids, phi = poids_segments(cr, s.regles, s.config.archetype, s.f)
        segments = assigner(cr, marques, poids, phi)
    tau = 0.0 if s.facile else float(s.archetype.get("anticipation_derive", s.niveau["anticipation_derive"]))
    cibles = {b: cible_de_marque(cr, s.regles, s.config.archetype, b, segments[b], tau, s.f) for b in marques}
    for b, c in cibles.items():
        ecart = f", écart de position {_fr(c.ecart, 2)}" if c.ecart is not None else ", idéaux inconnus"
        imitation = f", copie différenciée de {c.imitee}" if c.imitee else ""
        s.dire("STRATEGIE", f"Marque {b} : segment cible {c.segment}{ecart}{imitation}.")
    return cibles


# ----------------------------------------------------------------------------------------
# Étape 4 : tactique — prix
# ----------------------------------------------------------------------------------------
def _interpoler(niveaux: Sequence[tuple[float, float]], x: float, f: Any = None) -> float:
    """Interpolation linéaire (dans l'espace f) des utilités par niveau, constante au-delà des bornes."""
    f = f or (lambda v: v)
    xs = [f(v) for v, _ in niveaux]
    ys = [u for _, u in niveaux]
    return float(np.interp(f(x), xs, ys))


def meilleure_reponse(s: _Session, cr: Croyances, b: str, bas: float, haut: float, couts: Mapping[str, float]) -> float | None:
    """Expert (§4.4) : modèle logit de parts estimé sur ses propres données (utilités de la conjointe,
    notoriété de l'enquête, parts du panel, prix et caractéristiques publics) ; prix d'une grille de 13
    points qui maximise l'objectif de l'indice publié (contribution, part de valeur, croissance, en variations
    relatives), les concurrents gardant leurs prix."""
    segments = [x for x in cr.segments if x in cr.conjointe and cr.tailles.get(x, 0) > 0]
    marques = sorted(m for m in cr.prix if m in cr.physique)
    if not segments or b not in marques or haut <= bas:
        return None
    attributs = s.regles.monde["marches"][cr.marche]["attributs"]

    def utilites(seg: str, prix: Mapping[str, float]) -> np.ndarray:
        conj = cr.conjointe[seg]
        u = np.zeros(len(marques))
        for i, m in enumerate(marques):
            for k, niveaux in conj.items():
                if k == "prix":
                    u[i] += _interpoler(niveaux, prix[m])
                elif k in cr.physique[m]:
                    f, _ = transformation(attributs[k].get("f_k", "lineaire"))
                    u[i] += _interpoler(niveaux, cr.physique[m][k], f)
        return u

    def parts(seg: str, u: np.ndarray, lam: float) -> np.ndarray:
        a = np.array([cr.notoriete.get(m, {}).get(seg, 0.5) for m in marques])
        e = a * np.exp(lam * (u - u.max()))
        return e / e.sum()

    lambdas = np.geomspace(0.005, 0.5, 40)
    echelles = {}
    for seg in segments:
        u = utilites(seg, cr.prix)
        obs = np.array([cr.parts.get(seg, {}).get(m, 0.0) for m in marques])
        if obs.sum() <= 0:
            continue
        erreurs = [float(((parts(seg, u, lam) - obs) ** 2).sum()) for lam in lambdas]
        echelles[seg] = float(lambdas[int(np.argmin(erreurs))])
    if not echelles:
        return None
    propres = [m for m in marques if cr.entreprise_de.get(m) == s.f]
    nets = {m: s.facteur_net(m) for m in propres}
    grille = np.linspace(bas, haut, int(s.regles.valeur("m12.grille_prix_expert")))

    def composantes(p: float) -> tuple[float, float, float]:
        """(contribution, part de valeur, chiffre d'affaires) estimés de ses marques si `b` est au prix p."""
        prix = dict(cr.prix)
        prix[b] = p
        cn = ca = total = 0.0
        for seg, lam in echelles.items():
            q = parts(seg, utilites(seg, prix), lam) * cr.tailles[seg]
            for i, m in enumerate(marques):
                total += q[i] * prix[m]
                if m in nets:
                    ca += q[i] * prix[m] * nets[m]
                    cn += q[i] * (prix[m] * nets[m] - couts.get(m, 0.0))
        return cn, (ca / total if total > 0 else 0.0), ca

    # Objectif aligné sur l'indice publié (M08 §4.7) : variation relative de chaque composante par rapport
    # aux prix actuels, pondérée par les poids de l'indice (contribution, part de valeur, croissance).
    poids = s.regles.valeur("m08.indice.poids")
    w = (float(poids["contribution"]), float(poids["part_valeur"]), float(poids["croissance"]))
    reference = composantes(float(cr.prix[b]))
    if min(reference) <= 0:
        return None

    def objectif(p: float) -> float:
        return sum(wk * x / x0 for wk, x, x0 in zip(w, composantes(p), reference, strict=True))

    valeurs = [objectif(float(p)) for p in grille]
    return float(grille[int(np.argmax(valeurs))])


def prix_analogie(s: _Session, marche: str) -> float:
    """Prix moyen public (pondéré par les sièges) des marques des autres marchés : ancre d'un marché naissant."""
    autres = [m for mm, d in s.actualites["marches"].items() if mm != marche for m in d["marques"] if m.get("prix")]
    tot = sum(m["sieges"] for m in autres)
    return sum(m["sieges"] * m["prix"] for m in autres) / tot if tot > 0 else 0.0


def reference_ancree(s: _Session, cr: Croyances, segment: str) -> tuple[float, str]:
    """Prix de référence des concurrents ; sur un marché à moins de 3 marques concurrentes, mélangé au prix
    d'analogie (poids des concurrents manquants), faute de quoi des prix relatifs > 1 s'entraînent sans fin."""
    n = len({b for b in cr.prix if cr.entreprise_de.get(b) != s.f})
    if n >= 3:
        return prix_reference(cr, segment, s.f), f"prix de référence des concurrents sur {segment}"
    ancre = prix_analogie(s, cr.marche)
    if n == 0:
        return ancre, "prix moyen public des autres marchés (premier entrant)"
    ref = (n * prix_reference(cr, segment, s.f) + (3 - n) * ancre) / 3.0
    return ref, f"prix des {n} concurrent(s) sur {segment}, ancré sur le prix moyen des autres marchés"


def prix_vise(s: _Session, cr: Croyances, b: str, cible: Cible, menaces_b: Sequence[Mapping[str, Any]]) -> float:
    precedent = float(s.precedentes["mix"][b]["prix"])
    a = s.config.archetype
    if s.facile and a != "reactif":
        parts = cr.parts_publiques
        avant, apres = parts.get(s.t - 1, {}).get(b), parts.get(s.t, {}).get(b)
        delta = (apres - avant) / avant if avant and apres is not None and avant > 0 else 0.0
        pas = float(s.regles.valeur("m12.pas_prix_facile"))
        vise = precedent * (1.0 + max(-pas, min(pas, 0.5 * delta)))
        s.dire("PRIX", f"Marque {b} : part publique {_pct(delta, 1, True)} → prix visé {_fr(vise, 2)} € (règle de part relative).")
        return vise
    if a == "reactif":
        vise = prix_moyen(cr, s.f)
        s.dire("PRIX", f"Marque {b} : suit le prix moyen du marché, {_fr(vise, 2)} €.")
        return vise
    segment = cible.segment
    actuel = segment_principal(cr, b)
    seuil = float(s.regles.valeur("m12.seuil_ecart_rd"))
    transition = actuel is not None and actuel != segment and (cible.ecart is None or cible.ecart > seuil)
    reference, quoi = reference_ancree(s, cr, segment)
    relatif = sum(s.archetype["prix_relatif"]) / 2.0
    vise = relatif * reference
    motif = f"{_fr(relatif, 2)} × {quoi} ({_fr(reference, 2)} €)"
    if transition:
        # produit pas encore repositionné vers son nouveau segment : le prix est tenu
        vise = precedent
        motif = f"repositionnement de {actuel} vers {segment} en cours : prix tenu"
    if a == "suiveur" and cible.imitee:
        vise = cr.prix[cible.imitee] * (1.0 - float(s.archetype.get("rabais_imitation", 0.05)))
        motif = f"prix de {cible.imitee} ({_fr(cr.prix[cible.imitee], 2)} €) moins le rabais d'imitation"
    if a == "defenseur":
        baisses = [m for m in menaces_b if m["type"] == "prix"]
        if baisses:
            pire = min(baisses, key=lambda m: m["variation"])
            alignement = float(s.regles.valeur("m12.alignement_defenseur"))
            vise = precedent * (1.0 + alignement * pire["variation"])
            motif = (f"menace : {pire['concurrent']} {_pct(pire['variation'], 0, True)} sur {cible.segment} (prix publics) → "
                     f"alignement partiel {_pct(alignement * pire['variation'], 0, True)}")
    if s.expert:
        couts = {m: float(((s.rapport.get("capacite") or {}).get("cout_unitaire_estime") or {}).get(m, 0.0))
                 for m in cr.prix if cr.entreprise_de.get(m) == s.f}
        variation = float(s.regles.valeur("partie.max_variation_prix"))
        bas = max(precedent * (1 - variation) * 1.01, s.plancher(b) or 0.0)
        reponse = meilleure_reponse(s, cr, b, bas, precedent * (1 + variation) * 0.99, couts)
        if reponse is not None:
            w = float(s.regles.valeur("m12.poids_meilleure_reponse"))
            motif += f" ; meilleure réponse sur son modèle {_fr(reponse, 2)} € (poids {_pct(w, 0)})"
            vise = w * reponse + (1 - w) * vise
    s.dire("PRIX", f"Marque {b} : {motif} → prix visé {_fr(vise, 2)} €.")
    return vise


# ----------------------------------------------------------------------------------------
# Étape 4 : tactique — R&D et portefeuille
# ----------------------------------------------------------------------------------------
def _marque_du_projet(nom: str) -> str:
    return nom.split(" ")[0]


# ----------------------------------------------------------------------------------------
# Événements publics (M10 §4.6) : lus dans les actualités, jamais dans le moteur
# ----------------------------------------------------------------------------------------
def _evenements(s: _Session, code: str) -> list[Mapping[str, Any]]:
    return [e for e in s.actualites["environnement"].get("evenements", []) if e["code"] == code]


def seuils_reglementaires(s: _Session, marche: str) -> dict[str, float]:
    """Seuils des réglementations annoncées sur le marché (attribut -> seuil le plus exigeant). Le Facile ne
    réagit qu'à l'entrée en vigueur : il ne retient une réglementation que si elle s'applique en t+1 (§4.4)."""
    seuils: dict[str, float] = {}
    for e in _evenements(s, "EV-REG"):
        if e["marche"] != marche or (s.facile and e["periode_effet"] > s.t + 1):
            continue
        seuils[e["attribut"]] = max(seuils.get(e["attribut"], float("-inf")), float(e["seuil"]))
    return seuils


def conforme(spec: Mapping[str, float], seuils: Mapping[str, float]) -> bool:
    return all(float(spec[k]) >= v for k, v in seuils.items())


def mettre_en_conformite(s: _Session, marche: str, spec: Mapping[str, float]) -> dict[str, float]:
    """Relève les attributs réglementés au seuil (arrondi au pas du manuel, par excès)."""
    sortie = dict(spec)
    for k, v in seuils_reglementaires(s, marche).items():
        if sortie[k] < v:
            bas, haut = (float(x) for x in s.regles.monde["marches"][marche]["attributs"][k]["plage"])
            pas = 1.0 if haut - bas > 20 else 0.5
            sortie[k] = min(haut, math.ceil(v / pas) * pas)
    return sortie


def multiplicateur_cout(s: _Session, categorie: str, periode: int) -> float:
    f = 1.0
    for e in _evenements(s, "EV-COST"):
        if e["categorie"] == categorie and periode >= e["periode_effet"]:
            f *= 1.0 + float(e["variation"])
    return f


def hausse_prix_max(s: _Session, marche: str, periode: int) -> float | None:
    valeurs = [float(e["hausse_max"]) for e in _evenements(s, "EV-PRIX")
               if marche in e["marches"] and e["periode_effet"] <= periode < e["periode_effet"] + e["duree"]]
    return min(valeurs) if valeurs else None


def generation_annoncee(s: _Session, periode: int) -> bool:
    """Nouvelle génération de GPU en `periode` : calendrier du manuel ou événement EV-GPU annoncé."""
    return periode in (s.regles.valeur("m10.generations_gpu") or []) or \
        any(e["periode_effet"] == periode for e in _evenements(s, "EV-GPU"))


# ----------------------------------------------------------------------------------------
# Étape 4 : tactique — R&D, conformité réglementaire, entrée sur Codeq et portefeuille
# ----------------------------------------------------------------------------------------
def _montant_rd(s: _Session, p: Mapping[str, Any], plafond: float) -> float | None:
    """Financement d'un projet en cours : reste à financer d'après la dernière faisabilité (budget requis exact,
    +3 %) ou la dernière estimation immédiate (reste estimé à sa date, moins ce qui a été dépensé depuis), au plus
    `plafond` ; None si aucune n'est connue. Lu dans les rapports privés successifs de l'entreprise."""
    depense = float(p.get("depense", 0)) / 100.0
    for periode in range(s.t, -1, -1):
        rap = s.vue.rapports[periode]
        faisab = (rap.get("faisabilites") or {}).get(p["id"])
        estim = (rap.get("estimations") or {}).get(p["id"])
        if faisab is None and estim is None:
            continue
        if faisab is not None:
            total = faisab["budget_requis"] / 100.0 * 1.03
            reste = total - depense
        else:
            # l'estimation porte sur le reste avant la dépense de sa période
            total = estim / 100.0
            avant = next((float(q.get("depense", 0)) / 100.0 for q in rap.get("projets") or [] if q["id"] == p["id"]), 0.0)
            formulaires = ((rap.get("decisions") or {}).get("formulaires")) or {}
            avant -= sum(float(r.get("budget", 0.0)) for r in formulaires.get("rd", []) if r["projet"] == p["id"])
            reste = total - (depense - avant)
        if reste <= 0:
            reste = 0.05 * total  # projet dans la fenêtre d'achèvement : petit complément
        return round(min(reste, plafond), 2)
    return None


def _id_marque(s: _Session, marche: str, rang: int = 1) -> str:
    return f"{s.f}-{s.regles.codes_marches[marche]}-{rang:02d}"


def _prochaine_marque(s: _Session, marche: str) -> str:
    """Identifiant que recevra la prochaine marque de l'entreprise sur le marché (règle publique de M06)."""
    publiques = (s.vue.publique[s.t]["sous_etats"].get("portefeuille") or {}).get("marques") or []
    n = sum(1 for m in publiques if m["entreprise"] == s.f and m["marche"] == marche)
    return _id_marque(s, marche, n + 1)


@dataclasses.dataclass
class Entree:
    """Entrée sur Codeq décidée par le bot (§4.3, journal D28)."""

    segment: str | None = None
    lancement: dict[str, Any] | None = None  # action « lancer » de la période
    etudes: list[dict[str, Any]] = dataclasses.field(default_factory=list)


def declencheur_codeq(s: _Session) -> str | None:
    """Règle d'entrée de l'archétype (§4.3), sur données publiques ; None tant que l'entrée n'est pas décidée."""
    params = s.archetype.get("entree_codeq") or {}
    tour = s.t + 1
    if tour < int(params.get("tour_min", 1)):
        return None
    marches = s.actualites["marches"]
    codeq = marches.get("codeq", {})
    total = sum(float(m.get("taille_valeur", 0.0)) for m in marches.values())
    part = float(codeq.get("taille_valeur", 0.0)) / total if total > 0 else 0.0
    sieges = float(codeq.get("taille_sieges", 0.0))
    a = s.config.archetype
    if a == "reactif":
        rng = np.random.default_rng([s.config.graine, s.t, zlib.crc32(f"{s.f}:codeq".encode())])
        return "décision au hasard de sa graine" if rng.random() < float(params.get("probabilite", 0.25)) else None
    if "part_valeur_min" in params and part >= float(params["part_valeur_min"]):
        return f"Codeq pèse {_pct(part, 0)} de la valeur des deux marchés"
    if "tour_max" in params and tour >= int(params["tour_max"]) - 3:
        return f"lancement au tour {params['tour_max']} au plus tard"
    if params.get("taille_min") is not None:
        if sieges < float(params["taille_min"]):
            return None
        if params.get("concurrent_rentable"):
            rentables = {e["entreprise"] for e in s.actualites["entreprises"] if (e.get("contribution_nette") or 0.0) > 0}
            if not any(m["entreprise"] != s.f and m["valeur"] > 0 and m["entreprise"] in rentables
                       for m in codeq.get("marques", [])):
                return None
            return f"Codeq atteint {_fr(sieges, 0)} sièges et un concurrent y est rentable"
        return f"Codeq atteint {_fr(sieges, 0)} sièges"
    if "part_valeur_min" in params or "tour_max" in params:
        return None
    return "entrée précoce (archétype)"


def potentiels_e14(cr: Croyances, vue: VueEquipe) -> dict[str, float]:
    """Acheteurs potentiels à t+1 par segment, d'après la dernière prévision E14 (biaisée sur Codeq)."""
    etudes = vue.etudes_de_type("E14", cr.marche)
    if not etudes:
        return {}
    return {l["segment"]: float(l["acheteurs_potentiels"]) for l in etudes[-1]["tableaux"]["prevision"]
            if l["horizon"] == "t+1" and l["segment"] != "total"}


def segment_entree(s: _Session, cr: Croyances) -> str:
    """Segment visé à l'entrée : cibles de l'archétype, segment du leader (Suiveur), croissance (Prospecteur),
    sinon le plus grand potentiel (E14)."""
    taille = potentiels_e14(cr, s.vue)
    a = s.config.archetype
    cibles = [x for x in s.archetype.get("cibles", {}).get(cr.marche, []) if x in cr.segments]
    if cibles:
        return cibles[0]
    if a == "reactif":
        rng = np.random.default_rng([s.config.graine, s.t, zlib.crc32(f"{s.f}:segment".encode())])
        return cr.segments[int(rng.integers(len(cr.segments)))]
    if a == "suiveur":
        concurrentes = [b for b in cr.valeur if cr.entreprise_de.get(b) != s.f and cr.valeur[b] > 0]
        if concurrentes:
            lead = max(sorted(concurrentes), key=lambda b: cr.valeur[b])
            seg = segment_principal(cr, lead)
            if seg:
                return seg
    poids = {x: taille.get(x, 1.0) for x in cr.segments}
    if a == "prospecteur":
        poids = {x: v * (1.0 + cr.croissance_segments.get(x, 0.0)) ** 4 for x, v in poids.items()}
    return max(sorted(poids), key=lambda x: poids[x])


def recherche(s: _Session, cibles: Mapping[str, Cible], marques: Mapping[str, str], budget: float,
              cr_codeq: Croyances | None = None) -> tuple[list, list, list, dict, Entree]:
    """Projets (§4.4) : un projet par marque dont l'écart de position dépasse δ_RD ; Normal : estimation
    immédiate puis financement à l'estimation ; Expert : étude de faisabilité puis budget exact.
    Mise en conformité réglementaire et entrée sur Codeq (journal D28).
    Retourne (rd, estimations, portefeuille, intensites des marques modifiées, entrée)."""
    rd, estimations, portefeuille, modifiees = [], [], [], {}
    prioritaires: list[dict[str, Any]] = []  # conformité et entrée : coupés en dernier (§4.5)
    entree = Entree()
    projets = list(s.rapport.get("projets") or [])
    publiques = {m["id"]: m for m in ((s.vue.publique[s.t]["sous_etats"].get("portefeuille") or {}).get("marques") or [])}
    projets_utilises = {m.get("projet") for m in publiques.values()}
    max_estimations = int(s.regles.valeur("m06.max_estimations"))
    plafond = float(s.regles.valeur("m12.part_budget_rd_max")) * budget
    sur_codeq = "codeq" in marques.values()
    id_entree = _prochaine_marque(s, "codeq")
    abandons = set()
    apres_modification: dict[str, Mapping[str, float]] = {}  # marque -> caractéristiques après modification

    # conformité : un projet en cours qui ne respecte pas une réglementation annoncée est abandonné
    for p in projets:
        b = _marque_du_projet(p["nom"])
        seuils = seuils_reglementaires(s, p["marche"])
        if p["statut"] == "en_cours" and seuils and not conforme(p["attributs"], seuils):
            abandons.add(p["id"])
            rd.append({"projet": p["id"], "budget": 0.0, "abandon": True})
            s.dire("CONFORMITE", f"Projet {p['id']} abandonné : spécification sous le seuil réglementaire annoncé.")

    for p in projets:
        if p["id"] in abandons:
            continue
        b = _marque_du_projet(p["nom"])
        lancement = b == id_entree and p["marche"] == "codeq" and not sur_codeq
        if b not in marques and not lancement:
            continue
        if p["statut"] == "acheve" and p.get("periode_achevement") is not None and p["id"] not in projets_utilises:
            if lancement:
                entree.lancement = {"action": "lancer", "marque": id_entree, "nom": f"{s.f} Code", "marche": "codeq",
                                    "projet": p["id"]}
                portefeuille.append(entree.lancement)
                modifiees[id_entree] = (0.0, float(p["intensite_base"]))
                s.dire("PORTEFEUILLE", f"Projet {p['id']} achevé → lancement de la marque {id_entree} sur Codeq.")
            elif (publiques.get(b, {}).get("periode_modification") or 0) <= p["periode_creation"]:
                # un projet créé en P est plus récent que toute modification faite en P
                portefeuille.append({"action": "modifier", "marque": b, "projet": p["id"]})
                modifiees[b] = (float(publiques[b]["intensite_base"]), float(p["intensite_base"]))
                apres_modification[b] = p["attributs"]
                s.dire("PORTEFEUILLE", f"Marque {b} : projet {p['id']} achevé → modification de la marque.")
        elif p["statut"] == "en_cours":
            urgent = lancement or not conforme(publiques.get(b, {}).get("attributs") or p["attributs"],
                                               seuils_reglementaires(s, p["marche"]))
            cap = budget * float((s.archetype.get("entree_codeq") or {}).get("part_budget_max", 0)) if lancement else 0.0
            montant = _montant_rd(s, p, max(plafond, cap))
            if montant is not None:
                (prioritaires if urgent else rd).append({"projet": p["id"], "budget": montant})
                s.dire("RD", f"Projet {p['id']} : financé {_euros(montant)} (reste estimé moins dépense cumulée).")
            elif len(estimations) < max_estimations:
                rd.append({"projet": p["id"], "budget": 0.0})
                estimations.append(p["id"])
    occupees = {_marque_du_projet(p["nom"]) for p in projets if p["statut"] == "en_cours" and p["id"] not in abandons} \
        | set(modifiees)
    numeros = [int(p["id"].rsplit("-", 1)[1]) for p in projets if p["id"].rsplit("-", 1)[-1].isdigit()]
    numero = max(numeros, default=0)
    actifs = sum(1 for p in projets if p["statut"] == "en_cours" and p["id"] not in abandons)
    max_actifs = int(s.regles.valeur("m06.max_projets_actifs"))

    def creer(b: str, marche: str, spec: Mapping[str, float], financement: float, motif: str) -> None:
        nonlocal numero, actifs
        numero += 1
        ident = f"{s.f}-P{s.regles.codes_marches[marche]}-{numero:03d}"
        nouveau = {"projet": ident, "nouveau": True, "nom": f"{b} v{s.t + 1}", "marche": marche, "x": dict(spec),
                   "intensite_visee": "minimale", "budget": round(financement, 2)}
        if s.expert and financement == 0:
            nouveau["faisabilite"] = True
            motif += " ; étude de faisabilité"
        elif len(estimations) < max_estimations:
            estimations.append(ident)
            motif += " ; estimation immédiate demandée"
        (prioritaires if financement > 0 else rd).append(nouveau)
        actifs += 1
        s.dire("RD", f"{motif} → projet {ident}" + (f", financé {_euros(financement)} dès sa création." if financement else "."))

    # mise en conformité des marques (Normal et Expert dès l'annonce, Facile à l'entrée en vigueur), jugée sur
    # les caractéristiques après la modification de la période ; un projet en cours est conforme (sinon abandonné)
    en_developpement = {_marque_du_projet(p["nom"]) for p in projets if p["statut"] == "en_cours" and p["id"] not in abandons}
    for b in sorted(marques):
        seuils = seuils_reglementaires(s, marques[b])
        if b in en_developpement or not seuils or b not in publiques or actifs >= max_actifs \
                or conforme(apres_modification.get(b, publiques[b]["attributs"]), seuils):
            continue
        c = cibles.get(b)
        base = c.specification if c is not None and c.specification is not None and c.ecart is not None \
            and c.ecart > float(s.regles.valeur("m12.seuil_ecart_rd")) else publiques[b]["attributs"]
        spec = mettre_en_conformite(s, marques[b], base)
        montant = min(plafond, float(s.regles.valeur("m12.budget_conformite")[marques[b]]) * s.ipc)
        creer(b, marques[b], spec, montant, f"Marque {b} sous le seuil réglementaire annoncé ({', '.join(sorted(seuils))})")
        occupees.add(b)

    # entrée sur Codeq
    if not sur_codeq and cr_codeq is not None and not any(_marque_du_projet(p["nom"]) == id_entree and p["id"] not in abandons
                                                           and p["statut"] in ("en_cours", "acheve") for p in projets):
        motif = declencheur_codeq(s)
        if motif is not None:
            segment = segment_entree(s, cr_codeq)
            entree.segment = segment
            tau = 0.0 if s.facile else float(s.archetype.get("anticipation_derive", s.niveau["anticipation_derive"]))
            cible = cible_de_marque(cr_codeq, s.regles, s.config.archetype, id_entree, segment, tau, s.f)
            if cible.specification is None:
                entree.etudes = [{"type": "E5", "marche": "codeq", "renforce": False}]
                s.dire("CODEQ", f"Entrée décidée ({motif}) : besoins de {segment} inconnus → étude E5 sur Codeq.")
            elif 3 * plafond < float(s.regles.valeur("m12.budget_entree_codeq")) * s.ipc:
                s.dire("CODEQ", f"Entrée décidée ({motif}) mais reportée : le budget ({_euros(budget)}) ne permet pas de "
                       "financer le projet en trois périodes.")
            elif actifs < max_actifs:
                params = s.archetype.get("entree_codeq") or {}
                financement = 0.0
                if params.get("financement_immediat"):
                    financement = min(float(s.regles.valeur("m12.budget_entree_codeq")) * s.ipc,
                                      float(params.get("part_budget_max", 0.45)) * budget)
                creer(id_entree, "codeq", mettre_en_conformite(s, "codeq", cible.specification), financement,
                      f"Entrée sur Codeq ({motif}), segment {segment}")

    if s.facile and s.config.archetype != "reactif":
        return prioritaires + rd, estimations, portefeuille, modifiees, entree
    seuil = float(s.regles.valeur("m12.seuil_ecart_rd"))
    for b in sorted(marques):
        c = cibles.get(b)
        if b in occupees or c is None or actifs >= max_actifs:
            continue
        spec = None
        if s.config.archetype == "reactif":
            if s.rng.random() < float(s.archetype.get("probabilite_projet", 0.25)) and b in publiques:
                spec = dict(publiques[b]["attributs"])
                k = sorted(spec)[int(s.rng.integers(len(spec)))]
                _, haut = s.regles.monde["marches"][marques[b]]["attributs"][k]["plage"]
                spec[k] = float(min(haut, spec[k] * 2 if haut > 20 else spec[k] + 1))
        elif c.ecart is not None and c.ecart > seuil and c.specification is not None:
            spec = dict(c.specification)
        if spec is None or (budget > 0 and sum(r.get("budget", 0.0) for r in prioritaires + rd) > 0.3 * budget):
            continue
        ecart = f"écart {_fr(c.ecart, 2)} > {_fr(seuil, 2)}" if c.ecart is not None else "essai"
        creer(b, marques[b], mettre_en_conformite(s, marques[b], spec), 0.0, f"Marque {b} : {ecart}")
    return prioritaires + rd, estimations, portefeuille, modifiees, entree


# ----------------------------------------------------------------------------------------
# Étape 4 : tactique — communication, distribution, capacité
# ----------------------------------------------------------------------------------------
def habitudes_canaux(cr: Croyances, segment: str) -> dict[str, float]:
    h = cr.habitudes_canaux.get(segment, {})
    return {c: float(h.get(c, 0.0)) for c in ("direct", "app", "grands_comptes", "integrateurs")}


def medias(s: _Session, cr: Croyances, segment: str) -> dict[str, float]:
    defaut = s.regles.valeur("m12.medias_defaut")
    if s.config.archetype == "prospecteur":
        return _normaliser(defaut["prospecteur"])
    if s.expert and cr.habitudes_medias.get(segment):
        return _normaliser({c: p ** 2 for c, p in cr.habitudes_medias[segment].items()})
    h = habitudes_canaux(cr, segment)
    b2b = h["grands_comptes"] + h["integrateurs"] > 0.3
    return _normaliser(defaut["b2b" if b2b else "b2c"])


def objectifs(s: _Session, cr: Croyances, b: str, cible: Cible) -> list[dict[str, Any]]:
    """Les deux dimensions où (perception − position visée) × importance est le plus grand ; Normal et
    Expert ne visent une dimension que si le produit physique suit (pas d'écart de promesse)."""
    if cible.position is None or b not in cr.perceptions:
        return []
    poids = cr.poids(cible.segment)
    ecarts = {}
    for k in cr.attributs:
        if k not in cr.perceptions[b]:
            continue
        ecart = abs(cr.perceptions[b][k] - cible.position[k])
        if ecart < 0.3:
            continue
        if not s.facile and b in cr.physique:
            physique = abs(cr.perception_predite(s.regles, k, cr.physique[b][k]) - cible.position[k])
            if physique >= ecart:
                continue
        ecarts[k] = ecart * poids.get(k, 0.0)
    choix = sorted(ecarts, key=lambda k: (-ecarts[k], k))[: int(s.regles.valeur("partie.max_dimensions_objectif_perceptuel"))]
    return [{"dimension": k, "cible": round(cible.position[k], 2)} for k in choix]


def _reference_effectifs(s: _Session) -> dict[str, float]:
    """ETP par siège vendu dans le canal, tirés de la période 0 de l'entreprise (décisions et ventes par canal)."""
    initial = s.vue.rapports[0]
    formulaires = ((initial.get("decisions") or {}).get("formulaires")) or {}
    ventes = initial.get("ventes_canal") or {}
    ratios = {}
    for canal, cle in CANAUX_ETP.items():
        etp = sum(v.get(cle, 0) for v in formulaires.get("force_commerciale", {}).values())
        sieges = sum(float(v.get(canal, 0.0)) for v in ventes.values())
        if etp > 0 and sieges > 0:
            ratios[canal] = etp / sieges
    return ratios


def _effectif(s: _Session, b: str, canal: str, cle: str, demande: float, habitude: float) -> int:
    """Effectif visé = ETP de référence par siège × demande visée × part du canal chez le segment cible
    × multiplicateur de l'archétype ; variation bornée à ±20 % par période (coûts d'embauche et de départ)."""
    actuel = int(s.precedentes.get("force_commerciale", {}).get(b, {}).get(cle, 0))
    ratio = _reference_effectifs(s).get(canal)
    if ratio is None:
        return actuel
    vise = ratio * demande * habitude * float(s.archetype["effectifs"].get(canal, 1.0))
    if actuel == 0:
        return int(min(3, round(vise))) if vise >= 1.0 else 0
    lisse = s.lisser(float(actuel), vise)
    borne = float(s.regles.valeur("m12.variation_etp_max"))
    return max(0, round(min(max(lisse, actuel * (1 - borne)), actuel * (1 + borne))))


def _etudes(s: _Session, marches: Sequence[str]) -> list[dict[str, Any]]:
    panier = s.niveau["etudes"]
    types = list(panier.get("chaque_periode", []))
    if (s.t + 1) % 2 == 0:
        types += list(panier.get("une_sur_deux", []))
    return [{"type": e, "marche": m, "renforce": False} for m in marches for e in types]


def _prix_etude(s: _Session, type_etude: str, marche: str) -> float:
    prix = s.regles.valeur("m09.prix_etudes")[type_etude]
    return float(prix[marche] if isinstance(prix, Mapping) else prix) * s.ipc


def _cout_etudes(s: _Session, etudes: Sequence[Mapping[str, Any]]) -> float:
    facteur = float(s.regles.valeur("m09.echantillon_renforce")["cout"])
    return sum(_prix_etude(s, e["type"], e["marche"]) * (facteur if e["renforce"] else 1.0) for e in etudes)


def _priorites(s: _Session, croyances: Mapping[str, Croyances], marques: Mapping[str, str], cibles: Mapping[str, Cible]) -> dict[str, float]:
    """Part de l'enveloppe marketing de chaque marque : ventes en valeur, infléchies par l'archétype ; l'Expert
    tient compte de l'expérimentation publicitaire (E12) : effet rentable → +20 %, sinon −15 %."""
    poids = {}
    publiques = {m["id"]: m for m in ((s.vue.publique[s.t]["sous_etats"].get("portefeuille") or {}).get("marques") or [])}
    delta = float(s.regles.valeur("m09.delta_experimentation"))
    valeurs = {b: croyances[m].valeur.get(b, 0.0) for b, m in marques.items()}
    vendues = [v for v in valeurs.values() if v > 0]
    for b, m in marques.items():
        cr = croyances[m]
        # marque lancée (pas encore de ventes) : poids moyen des marques de l'entreprise (soutien de lancement)
        w = max(valeurs[b], 1.0) if b in publiques else (sum(vendues) / len(vendues) if vendues else 1.0)
        cibles_a = set(s.archetype.get("cibles", {}).get(m, []))
        if cibles_a and cibles[b].segment in cibles_a:
            w *= 1.5
        recente = max(publiques.get(b, {}).get("periode_lancement") or 0, publiques.get(b, {}).get("periode_modification") or 0) \
            if b in publiques else s.t + 1
        if s.config.archetype == "prospecteur" and recente >= s.t - 1 and s.t > 0:
            w *= 1.5
        if s.expert and b in cr.effets_pub and "part_volume" in cr.effets_pub[b]:
            marge = cr.prix.get(b, 0.0) * s.facteur_net(b) - float(((s.rapport.get("capacite") or {}).get("cout_unitaire") or {}).get(b, 0.0))
            gain = cr.effets_pub[b]["part_volume"] * sum(cr.ventes.values()) * marge
            cout = delta * float((s.precedentes["mix"].get(b, {}).get("pub") or {}).get("budget", 0.0))
            w *= 1.2 if gain > cout else 0.85
            s.dire("COMMUNICATION", f"Marque {b} : expérimentation, gain estimé {_euros(gain)} pour {_euros(cout)} de publicité en plus.")
        poids[b] = w
    tot = sum(poids.values())
    return {b: w / tot for b, w in poids.items()} if tot > 0 else {b: 1.0 / len(marques) for b in marques}


def _segment_secondaire(cr: Croyances, b: str, principal: str) -> str | None:
    presence = {x: cr.parts.get(x, {}).get(b, 0.0) * max(cr.tailles.get(x, 0.0), 1e-9) for x in cr.segments if x != principal}
    if not presence or max(presence.values()) <= 0:
        return None
    return max(sorted(presence), key=lambda x: presence[x])


def _achat_parc(s: _Session, marques: Mapping[str, str], plans: Mapping[str, float]) -> float:
    """§4.4 : achat si l'utilisation du parc dépasse le seuil deux périodes de suite et qu'aucune génération
    de GPU n'est annoncée pour t+1 (le Facile l'ignore) ; vise la fraction de charge de base de l'archétype."""
    if s.t < 1:
        return 0.0
    seuil = float(s.regles.valeur("m12.seuil_achat_parc"))
    utilisations = [((s.vue.rapports[p].get("capacite") or {}).get("utilisation_parc") or {}).get(s.f, 0.0) for p in (s.t - 1, s.t)]
    if min(utilisations) <= seuil:
        return 0.0
    if not s.facile and generation_annoncee(s, s.t + 1):
        s.dire("CAPACITE", "Génération de GPU annoncée pour la période suivante : achat de parc reporté.")
        return 0.0
    cap = s.rapport.get("capacite") or {}
    intensites = cap.get("intensite") or {}
    besoin = float(s.archetype["part_charge_base_parc"]) * sum(plans[b] * float(intensites.get(b, 0.0)) for b in marques)
    parc = sum(float(l["capacite"]) for l in (cap.get("parc") or {}).get(s.f, []))
    manque = besoin - parc
    if manque <= 0:
        return 0.0
    ca = next((e["chiffre_affaires"] for e in s.actualites["entreprises"] if e["entreprise"] == s.f), 0.0)
    plafond = max(float(s.regles.valeur("m07.plafond_invest_min")) * s.ipc, float(s.regles.valeur("m07.plafond_invest_ratio")) * ca)
    prix_parc = float(s.actualites["environnement"]["prix_calcul_suivant"]["parc"])
    achat = float(math.floor(min(manque, 0.9 * plafond / prix_parc))) if prix_parc > 0 else 0.0
    if achat > 0:
        s.dire("CAPACITE", f"Utilisation du parc {_pct(utilisations[-1], 0)} → achat de {_fr(achat, 0)} UC.")
    return achat


def engagements(s: _Session, decisions: Mapping[str, Any]) -> dict[str, float]:
    """Dépenses couvertes par le budget, en euros, selon le barème du manuel (M08 §4.1)."""
    cout_etp = s.regles.valeur("m04.cout_etp")
    pub = sum(m["pub"]["budget"] for m in decisions["mix"].values())
    digital = sum(f["budget_app"] + f["budget_direct"] for f in decisions["force_commerciale"].values())
    apres = {c: sum(f[cle] for f in decisions["force_commerciale"].values()) for c, cle in CANAUX_ETP.items()}
    effectifs = (s.rapport.get("force_commerciale") or {}).get("effectifs") or {}
    avant = {c: sum(int(v.get(c, 0)) for v in effectifs.values()) for c in CANAUX_ETP}
    ipc_fc = s.ipc * multiplicateur_cout(s, "commerciaux", s.t + 1)  # hausses de coûts annoncées (EV-COST)
    etp = sum(n * float(cout_etp[c]) * ipc_fc for c, n in apres.items())

    def moyen(compo: Mapping[str, int]) -> float:
        tot = sum(compo.values())
        return sum(n * float(cout_etp[c]) * ipc_fc for c, n in compo.items()) / tot if tot else 0.0

    delta = sum(apres.values()) - sum(avant.values())
    if delta > 0:
        mouvements = delta * moyen(apres) * float(s.regles.valeur("m04.cout_recrutement"))
    else:
        mouvements = -delta * moyen(avant) * float(s.regles.valeur("m04.cout_licenciement"))
    fixes = _cout_etudes(s, decisions["etudes"]) + sum(r["budget"] for r in decisions["rd"]) \
        + sum(float(s.regles.valeur("m06.cout_faisabilite")) * s.ipc for r in decisions["rd"] if r.get("faisabilite"))
    return {"pub": pub, "digital": digital, "etp": etp, "mouvements": mouvements, "fixes": fixes,
            "total": pub + digital + etp + mouvements + fixes}


def _conformite_budget(s: _Session, decisions: dict[str, Any], plafond: float, budget: float) -> None:
    """Ramène les dépenses sous le plafond visé, dans l'ordre inverse des priorités (§4.4) : publicité et
    digital, puis financement R&D, puis études (de la dernière à la première), enfin recrutements."""
    depart = engagements(s, decisions)
    if depart["total"] <= plafond:
        s.dire("BUDGET", f"Dépenses prévues {_euros(depart['total'])} pour un budget de {_euros(budget)}.")
        return
    mesures = []
    e = depart
    variables = e["pub"] + e["digital"]
    reste = plafond - (e["total"] - variables)
    facteur = max(0.0, min(1.0, reste / variables)) if variables > 0 else 1.0
    if facteur < 1.0:
        for m in decisions["mix"].values():
            m["pub"]["budget"] = round(m["pub"]["budget"] * facteur, 2)
        for fc in decisions["force_commerciale"].values():
            fc["budget_app"] = round(fc["budget_app"] * facteur, 2)
            fc["budget_direct"] = round(fc["budget_direct"] * facteur, 2)
        mesures.append(f"publicité et digital × {_fr(facteur, 2)}")
    e = engagements(s, decisions)
    for r in reversed(decisions["rd"]):
        if e["total"] <= plafond:
            break
        if r["budget"] > 0:
            # réduit juste assez ; reporté entièrement si le reste ne vaut pas la peine (moins de 20 %)
            reduit = r["budget"] - (e["total"] - plafond)
            r["budget"] = round(reduit, 2) if reduit >= 0.2 * r["budget"] else 0.0
            mesures.append(f"financement du projet {r['projet']} " + (f"réduit à {_euros(r['budget'])}" if r["budget"] else "reporté"))
            e = engagements(s, decisions)
    while e["total"] > plafond and decisions["etudes"]:
        retiree = decisions["etudes"].pop()
        mesures.append(f"étude {retiree['type']} annulée")
        e = engagements(s, decisions)
    if e["total"] > plafond:
        # pas de recrutement : effectifs ramenés au niveau de la période (un départ coûterait davantage)
        effectifs = (s.rapport.get("force_commerciale") or {}).get("effectifs") or {}
        for b, fc in decisions["force_commerciale"].items():
            for canal, cle in CANAUX_ETP.items():
                fc[cle] = min(fc[cle], int(effectifs.get(b, {}).get(canal, fc[cle])))
        mesures.append("recrutements annulés")
        e = engagements(s, decisions)
    s.dire("BUDGET", f"Dépenses ramenées de {_euros(depart['total'])} à {_euros(e['total'])} (budget {_euros(budget)}) : "
           + " ; ".join(mesures) + ".")


def cout_lancement(s: _Session, intensite: float) -> float | None:
    """Coût unitaire estimé d'une marque à lancer : intensité du projet × coût par UC de ses marques actuelles."""
    cap = s.rapport.get("capacite") or {}
    couts = cap.get("cout_unitaire_estime") or {}
    intensites = cap.get("intensite") or {}
    ratios = sorted(float(couts[b]) / float(intensites[b]) for b in couts if float(intensites.get(b, 0.0)) > 0)
    return intensite * ratios[len(ratios) // 2] if ratios else None


def segment_du_projet(s: _Session, cr: Croyances, spec: Mapping[str, float]) -> str:
    """Segment dont l'idéal estimé est le plus proche de la perception attendue de la spécification."""
    attendue = {k: cr.perception_predite(s.regles, k, float(spec[k])) for k in cr.attributs}
    candidats = [x for x in cr.segments if cr.ideaux.get(x)]
    if not candidats:
        return segment_entree(s, cr)
    return min(candidats, key=lambda x: (sum(cr.poids(x)[k] * (attendue[k] - cr.ideaux[x].get(k, attendue[k])) ** 2
                                             for k in cr.attributs), x))


def prix_lancement(s: _Session, cr: Croyances, b: str, cible: Cible, cout: float | None) -> float:
    """Prix d'une marque lancée : prix de référence des concurrents sur le segment (Suiveur : marque imitée
    −5 %) ; premier entrant : prix moyen public de ses autres marchés (analogie), × prix relatif de l'archétype.
    Plancher prudent : coût estimé couvert dans le canal le moins rémunérateur, avec 10 % de marge (§4.4)."""
    relatif = sum(s.archetype["prix_relatif"]) / 2.0
    if s.config.archetype == "suiveur" and cible.imitee:
        vise = cr.prix[cible.imitee] * (1.0 - float(s.archetype.get("rabais_imitation", 0.05)))
        motif = f"prix de {cible.imitee} moins le rabais d'imitation"
    else:
        reference, quoi = reference_ancree(s, cr, cible.segment)
        vise = relatif * reference
        motif = f"{_fr(relatif, 2)} × {quoi} ({_fr(reference, 2)} €)"
    if cout is not None:
        canaux = s.regles.groupe("m04.canaux")
        facteur = min((1 - c["remise"]) * (1 - c["frais_marge"]) for c in canaux.values())
        plancher = 1.1 * 1.02 * cout / facteur
        if vise < plancher:
            vise, motif = plancher, motif + f", relevé au plancher prudent {_fr(plancher, 2)} €"
    s.dire("PRIX", f"Lancement de {b} : {motif} → {_fr(vise, 2)} €.")
    return vise


def _journal(s: _Session, marques: Mapping[str, str], demandes: Mapping[str, float]) -> dict[str, Any]:
    """Prévisions de la période t+1 avec intervalle (M11 §4.5)."""
    e = float(s.niveau["intervalle_journal"])
    previsions = [{"indicateur": "ventes", "marque": b, "valeur": round(v), "intervalle": [round(v * (1 - e)), round(v * (1 + e))]}
                  for b, v in sorted(demandes.items())]
    cn = next((x["contribution_nette"] for x in s.actualites["entreprises"] if x["entreprise"] == s.f), None)
    if cn is not None and s.t >= 1:
        previsions.append({"indicateur": "contribution_nette", "valeur": round(cn),
                           "intervalle": [round(cn - abs(cn) * e), round(cn + abs(cn) * e)]})
    return {"previsions": previsions}


def decider(vue: VueEquipe, regles: ReglesPubliques, config: ConfigBot) -> DecisionBot:
    """Jeu de décisions de l'entreprise `vue.entreprise` pour la période `vue.periode + 1`."""
    s = _Session(vue, regles, config)
    marques = s.marques()
    budget = s.budget()
    marches = sorted(set(marques.values()))
    eta = float(s.niveau["lissage_croyances"])
    croyances = {m: percevoir(vue, regles, m, eta, "conjointe" if s.expert else "declarees") for m in marches}
    # Codeq vu de l'extérieur : prévision E14 (veille) et besoins E5 avant l'entrée
    cr_codeq = percevoir(vue, regles, "codeq", eta, "declarees") \
        if "codeq" in regles.monde["marches"] and "codeq" not in marches else None
    for m, cr in croyances.items():
        if cr.perimees:
            s.dire("PERCEPTION", f"{m} : croyances anciennes ({', '.join(sorted(cr.perimees))}).")

    # 2–3. diagnostic et stratégie
    cibles: dict[str, Cible] = {}
    menaces_par_marque: dict[str, list] = {}
    for m in marches:
        propres = sorted(b for b, mm in marques.items() if mm == m)
        cibles.update(strategie(s, croyances[m], propres))
        for b in propres:
            menaces_par_marque[b] = menaces(croyances[m], regles, s.f, b, cibles[b].segment)
            for menace in menaces_par_marque[b]:
                s.dire("DIAGNOSTIC", f"Marque {b} : menace {menace['type']} de {menace['concurrent']}.")

    # 4. tactique : études, R&D et portefeuille (montants fixes du budget)
    rd, estimations, portefeuille, modifiees, entree = recherche(s, cibles, marques, budget, cr_codeq)
    lancees: set[str] = set()
    if entree.lancement is not None and cr_codeq is not None:
        nouvelle = entree.lancement["marque"]
        projet = next(p for p in s.rapport["projets"] if p["id"] == entree.lancement["projet"])
        segment = segment_du_projet(s, cr_codeq, projet["attributs"])
        marques[nouvelle] = "codeq"
        croyances["codeq"] = cr_codeq
        tau = 0.0 if s.facile else float(s.archetype.get("anticipation_derive", s.niveau["anticipation_derive"]))
        cibles[nouvelle] = cible_de_marque(cr_codeq, regles, config.archetype, nouvelle, segment, tau, s.f)
        menaces_par_marque[nouvelle] = []
        lancees.add(nouvelle)
        s.dire("STRATEGIE", f"Marque {nouvelle} : lancement sur Codeq, segment cible {segment}.")
    etudes = _etudes(s, sorted(set(marques.values())))
    if cr_codeq is not None and not lancees:
        etudes += [e for e in [{"type": "E14", "marche": "codeq", "renforce": False}, *entree.etudes] if e not in etudes]
    cout_etudes = _cout_etudes(s, etudes)
    cout_rd = sum(r["budget"] for r in rd) + sum(float(regles.valeur("m06.cout_faisabilite")) * s.ipc for r in rd if r.get("faisabilite"))

    # capacité visée
    plans, demandes = {}, {}
    for b, m in marques.items():
        cr = croyances[m]
        if b in lancees:
            potentiel = potentiels_e14(cr, vue).get(cibles[b].segment, 0.0)
            presents = len({x for x in cr.prix if cr.entreprise_de.get(x) != s.f})
            demandes[b] = float(regles.valeur("m12.part_lancement")) * potentiel / (1 + presents)
            plans[b] = demandes[b] * (1 + float(s.archetype["marge_capacite"]))
            continue
        g = cr.croissance
        hausse = float(s.archetype.get("croissance_part", 0.0))
        demandes[b] = s.demande(b) * (1 + g) * (1 + hausse)
        plans[b] = demandes[b] * (1 + float(s.archetype["marge_capacite"]))

    # enveloppe marketing
    reserve = float(s.niveau["marge_budget"])
    plafond = budget * (1 - reserve)
    disponible = max(0.0, budget - cout_etudes - cout_rd)
    alpha = float(s.archetype["part_budget_marketing"])
    if config.archetype == "reactif" and s.t >= 1:
        cn = [next((e["contribution_nette"] for e in vue.actualites[p]["entreprises"] if e["entreprise"] == s.f), 0.0)
              for p in (s.t - 1, s.t)]
        if cn[1] < cn[0]:
            alpha *= 0.8
            s.dire("BUDGET", "Contribution en baisse → coupe de 20 % de l'enveloppe marketing.")
    enveloppe = alpha * disponible
    priorites = _priorites(s, croyances, marques, cibles)
    part_digital = float(s.archetype["part_digital"])

    mix, force = {}, {}
    variation = float(regles.valeur("partie.max_variation_prix"))
    pub_cibles: dict[str, float] = {}
    for b, m in sorted(marques.items()):
        cr, cible = croyances[m], cibles[b]
        prec = s.precedentes["mix"].get(b, {})
        prec_pub = (prec.get("pub") or {}).get("budget", 0.0)
        vise_pub = enveloppe * priorites[b] * (1 - part_digital)
        pub_cibles[b] = vise_pub if b in lancees else s.lisser(prec_pub, vise_pub)  # lancement : sans lissage
        # prix
        if b in lancees:
            prix = prix_lancement(s, cr, b, cible, cout_lancement(s, modifiees[b][1]))
        else:
            p_prec = float(prec["prix"])
            vise = prix_vise(s, cr, b, cible, menaces_par_marque.get(b, []))
            prix = s.lisser(p_prec, vise)
            if b not in modifiees:
                prix = min(max(prix, p_prec * (1 - variation) * 1.01), p_prec * (1 + variation) * 0.99)
            plancher = s.plancher(b)
            if b in modifiees and plancher is not None:
                ancien, nouveau = modifiees[b]
                plancher *= 1.3 * max(1.0, nouveau / ancien) if ancien > 0 else 1.3
            if plancher is not None and prix < plancher:
                s.dire("PRIX", f"Marque {b} : prix relevé au plancher prudent {_fr(plancher, 2)} € (anti-dumping).")
                prix = plancher
            controle = hausse_prix_max(s, m, s.t + 1)
            if controle is not None and b not in modifiees and prix > p_prec * (1 + controle):
                prix = p_prec * (1 + controle) * 0.999
                s.dire("PRIX", f"Marque {b} : contrôle des prix annoncé, hausse limitée à {_pct(controle, 0)}.")
        # capacité
        plan = max(0, round(s.lisser(float(prec.get("plan_capacite", plans[b])), plans[b])))
        s.dire("CAPACITE", f"Marque {b} : demande {_fr(s.demande(b), 0)} sièges, croissance estimée {_pct(cr.croissance, 1, True)} → plan {_fr(plan, 0)}.")
        segments_pub = {cible.segment: float(regles.valeur("m12.part_segment_principal"))}
        actuel = segment_principal(cr, b)
        secondaire = actuel if actuel and actuel != cible.segment else _segment_secondaire(cr, b, cible.segment)
        if secondaire:
            segments_pub[secondaire] = 1.0 - segments_pub[cible.segment]
        else:
            segments_pub[cible.segment] = 1.0
        mix[b] = {
            "prix": round(prix, 2),
            "plan_capacite": int(plan),
            "pub": {"budget": 0.0, "part_recherche": float(s.niveau["part_recherche"]),
                    "segments": _normaliser(segments_pub), "medias": medias(s, cr, cible.segment)},
            "objectifs_perceptuels": objectifs(s, cr, b, cible),
        }
        # distribution
        h = habitudes_canaux(cr, cible.segment)
        if b in lancees and not any(h.values()):
            h = dict.fromkeys(h, 0.25)  # habitudes d'achat inconnues avant l'entrée : répartition uniforme
        prec_fc = s.precedentes.get("force_commerciale", {}).get(b, {})
        digital = enveloppe * priorites[b] * part_digital
        poids_app = h["app"] / (h["app"] + h["direct"]) if h["app"] + h["direct"] > 0 else 0.5
        force[b] = {
            "budget_app": max(0.0, round(s.lisser(prec_fc.get("budget_app", 0.0), digital * poids_app), 2)),
            "budget_direct": max(0.0, round(s.lisser(prec_fc.get("budget_direct", 0.0), digital * (1 - poids_app)), 2)),
        }
        for canal, cle in CANAUX_ETP.items():
            force[b][cle] = _effectif(s, b, canal, cle, demandes[b], h[canal])
    for b in mix:
        mix[b]["pub"]["budget"] = max(0.0, round(pub_cibles[b], 2))

    capacite = {"achat_parc_uc": _achat_parc(s, marques, plans), "priorite": []}
    decisions = {
        "portefeuille": portefeuille,
        "rd": rd,
        "estimations_immediates": estimations,
        "mix": mix,
        "force_commerciale": force,
        "capacite": capacite,
        "initiatives": [],
        "etudes": etudes,
    }
    _conformite_budget(s, decisions, plafond, budget)
    journal = _journal(s, marques, demandes)
    diagnostic = {
        "cibles": {b: {"segment": c.segment, "ecart": c.ecart, "imitee": c.imitee,
                       "position": dict(c.position) if c.position else None} for b, c in cibles.items()},
        "menaces": menaces_par_marque,
        "budget": budget,
    }
    return DecisionBot(s.f, s.t + 1, decisions, journal, tuple(s.lignes), diagnostic)
