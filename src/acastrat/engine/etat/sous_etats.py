"""Sous-états du moteur, un par module propriétaire (`05-graphe-causal.md` §4).

Les sous-états sont immuables (dataclasses gelées, tuples et dictionnaires figés).
Seuls les sous-états utilisés par l'incrément courant sont définis ; les autres
seront ajoutés avec leur module.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

import numpy as np

from .visibilite import CONSOLE, PRIVE, PUBLIC, champ

# Sous-état -> module propriétaire (seul écrivain).
PROPRIETAIRES: Mapping[str, str] = MappingProxyType(
    {
        "env": "M10",
        "demande": "M05",
        "portefeuille": "M06",
        "perceptions": "M02",
        "communication": "M03",
        "distribution": "M04",
        "capacite": "M07",
        "marche": "M01",
        "finance": "M08",
        "bots": "M12",
    }
)


def figer(valeur: Any) -> Any:
    """Gèle récursivement dictionnaires, listes et tableaux NumPy (immuabilité de l'état)."""
    if isinstance(valeur, Mapping):
        return MappingProxyType({k: figer(v) for k, v in sorted(valeur.items())})
    if isinstance(valeur, (list, tuple)):
        return tuple(figer(v) for v in valeur)
    if isinstance(valeur, np.ndarray):
        copie = np.array(valeur, copy=True)
        copie.flags.writeable = False
        return copie
    return valeur


@dataclasses.dataclass(frozen=True)
class EtatEnvironnement:
    """M10. Macroéconomie, indice des prix (coûts publiés à l'avance) et besoins des segments."""

    inflation: float = champ(PUBLIC)
    ipc: float = champ(PUBLIC)
    ipc_suivant: float = champ(PUBLIC)
    croissance_pib: float = champ(PUBLIC)  # y_t
    alternatives_gratuites: float = champ(CONSOLE)  # Φ_t
    ideaux: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # segment -> attribut -> z̄ (1–7)
    importances: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # segment -> attribut -> ω̄
    prix_ideal: Mapping[str, float] = champ(CONSOLE)  # segment -> p̂ (€ / siège-année)
    prix_calcul: Mapping[str, float] = champ(PUBLIC, default_factory=dict)  # cloud, parc, opex (€ / UC), période t
    prix_calcul_suivant: Mapping[str, float] = champ(PUBLIC, default_factory=dict)  # mêmes prix en t+1 (annoncés)
    # événements annoncés jusqu'en t (M10 §4.6), avec leurs paramètres : publics dès l'annonce
    evenements: tuple[Mapping[str, Any], ...] = champ(PUBLIC, default=())
    croissance_pib_suivante: float | None = champ(PUBLIC, default=None)  # prévision des économistes pour t+1


@dataclasses.dataclass(frozen=True)
class EtatDemande:
    """M05. Taille et maturité des segments (par segment ; les noms de segments sont uniques)."""

    population: Mapping[str, float] = champ(CONSOLE)  # M_{s,t}
    eveil: Mapping[str, float] = champ(CONSOLE)  # A_{s,t}
    potentiel: Mapping[str, float] = champ(CONSOLE)  # P_{s,t} = M · A
    v0: Mapping[str, float] = champ(CONSOLE)  # attrait de l'option extérieure
    v0_ref: Mapping[str, float] = champ(CONSOLE)  # ancre calibrée en période 0


@dataclasses.dataclass(frozen=True)
class Marque:
    id: str = champ(PUBLIC)
    entreprise: str = champ(PUBLIC)
    marche: str = champ(PUBLIC)
    nom: str = champ(PUBLIC)
    periode_lancement: int = champ(PUBLIC)
    statut: str = champ(PUBLIC)  # "active" | "retiree"
    attributs: Mapping[str, float] = champ(PUBLIC, default_factory=dict)  # valeurs physiques x_{b,k}
    intensite_base: float = champ(PUBLIC, default=0.0)  # I^0_b : UC par siège-année pour 100 000 premiers sièges
    projet: str = champ(PUBLIC, default="")  # projet R&D de base (version de modèle commercialisée)
    periode_modification: int | None = champ(PUBLIC, default=None)  # dernière modification (nouveau projet)
    periode_retrait: int | None = champ(PUBLIC, default=None)


@dataclasses.dataclass(frozen=True)
class Projet:
    """Projet R&D (version de modèle), M06 §3. BR et I_min restent cachés (console) sauf faisabilité."""

    id: str = champ(PRIVE)  # F1-PD-003
    entreprise: str = champ(PRIVE)
    marche: str = champ(PRIVE)
    nom: str = champ(PRIVE)
    attributs: Mapping[str, float] = champ(PRIVE)  # spécification x (valeurs physiques)
    intensite_visee: float | None = champ(PRIVE)  # I^req ; None = « minimale »
    intensite_min: float = champ(CONSOLE)  # I_min(x)
    intensite_base: float = champ(PRIVE)  # I^0 = max(I^req, I_min), connue à l'achèvement
    budget_requis: int = champ(CONSOLE)  # BR en centimes, indexé chaque période d'inachèvement
    depense: int = champ(PRIVE)  # B^cum en centimes
    statut: str = champ(PRIVE)  # "en_cours" | "acheve" | "abandonne"
    periode_creation: int = champ(PRIVE)
    periode_achevement: int | None = champ(PRIVE, default=None)


@dataclasses.dataclass(frozen=True)
class EtatPortefeuille:
    """M06. Marques commercialisées, projets R&D, résultats de faisabilité et d'estimation."""

    marques: tuple[Marque, ...] = champ(PUBLIC)
    projets: tuple[Projet, ...] = champ(PRIVE, default=())
    # projet -> {periode, intensite_min, budget_requis, budget_restant} (centimes), étude de la période
    faisabilites: Mapping[str, Mapping[str, Any]] = champ(PRIVE, default_factory=dict)
    # entreprise -> projet -> estimation immédiate du budget restant (centimes), période courante
    estimations: Mapping[str, Mapping[str, int]] = champ(PRIVE, default_factory=dict)
    # projet -> {probabilite, tirage, acheve} : évaluation de fin de période (audit)
    achevements: Mapping[str, Mapping[str, Any]] = champ(CONSOLE, default_factory=dict)
    # marque retirée dans la période -> coût de retrait (centimes)
    couts_retrait: Mapping[str, int] = champ(PRIVE, default_factory=dict)
    # réglementation annoncée -> marques actives sous le seuil (M06 §4.7), évalué après les opérations
    non_conformes: Mapping[str, tuple[str, ...]] = champ(PUBLIC, default_factory=dict)

    def projet(self, ident: str) -> Projet | None:
        return next((p for p in self.projets if p.id == ident), None)

    def marque(self, ident: str) -> Marque | None:
        return next((m for m in self.marques if m.id == ident), None)

    def actives(self, entreprise: str | None = None) -> tuple[Marque, ...]:
        return tuple(
            m for m in self.marques if m.statut == "active" and (entreprise is None or m.entreprise == entreprise)
        )


@dataclasses.dataclass(frozen=True)
class EtatPerceptions:
    """M02. Perceptions des marques sur l'échelle 1–7 et positions sur les axes de la carte."""

    ancres: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> attribut -> o = f_k(x)
    base: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> attribut -> B
    decalage: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> attribut -> Δ
    perceptions: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> attribut -> q = clip(B + Δ)
    ecart_promesse: Mapping[str, float] = champ(CONSOLE)  # marque -> G
    axes: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> axe -> Ax (−10 à +10)


@dataclasses.dataclass(frozen=True)
class EtatCommunication:
    """M03. Actifs médiatiques, notoriété, activation."""

    notoriete: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> segment -> a
    activation: Mapping[str, Mapping[str, float]] = champ(CONSOLE)  # marque -> segment -> Act
    adstock: Mapping[str, Mapping[str, Mapping[str, float]]] = champ(CONSOLE)  # marque -> segment -> catégorie -> S
    pression: Mapping[str, float] = champ(CONSOLE)  # marque -> G_b (vers M04)
    media_effectif: Mapping[str, int] = champ(CONSOLE)  # marque -> M^eff (centimes)
    depense_digitale: Mapping[str, float] = champ(CONSOLE)  # marché -> dépense de l'industrie en digital payant (€)


@dataclasses.dataclass(frozen=True)
class EtatDistribution:
    """M04. Effectifs commerciaux, couverture et prix nets."""

    # marque -> canal -> ETP
    effectifs: Mapping[str, Mapping[str, int]] = champ(PRIVE)
    # entreprise -> {"recrues": n, "departs": n} (effectif total ; vide en période 0)
    mouvements: Mapping[str, Mapping[str, int]] = champ(PRIVE)
    # entreprise -> ψ, productivité moyenne de l'effectif (recrues à mi-productivité)
    productivite: Mapping[str, float] = champ(PRIVE)
    # marque -> canal -> couverture [0, 1]
    couverture: Mapping[str, Mapping[str, float]] = champ(CONSOLE, default_factory=dict)
    # marque -> canal -> prix net unitaire pn = p (1 − δ_c)(1 − m_c), en euros
    prix_nets: Mapping[str, Mapping[str, float]] = champ(PRIVE, default_factory=dict)


@dataclasses.dataclass(frozen=True)
class EtatCapacite:
    """M07. Capacité de calcul, parc GPU et coûts de service. UC : unités de calcul ; montants en centimes."""

    plafond: Mapping[str, float] = champ(PRIVE)  # marque -> K_b = 1,2 · Pl_b (sièges)
    intensite: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> I_{b,t} (UC / siège)
    cumul: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> sièges cumulés servis (fin de période)
    parc: Mapping[str, tuple] = champ(PRIVE, default_factory=dict)  # entreprise -> lots {periode_achat, capacite, valeur, opex}
    allocation: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> own_b (UC du parc)
    reservation: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> Rc_b (UC cloud réservées)
    sieges_servis: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> S_b
    couts: Mapping[str, Mapping[str, int]] = champ(PRIVE, default_factory=dict)  # marque -> composante -> centimes
    inutilise: Mapping[str, Mapping[str, int]] = champ(PRIVE, default_factory=dict)  # entreprise -> composante -> centimes
    investissement: Mapping[str, int] = champ(PRIVE, default_factory=dict)  # entreprise -> achat de parc de la période
    utilisation_parc: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # entreprise -> Σ Uown / Cap^own
    cout_unitaire: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> € par siège servi
    cout_unitaire_estime: Mapping[str, float] = champ(PRIVE, default_factory=dict)  # marque -> € par siège en t+1


@dataclasses.dataclass(frozen=True)
class FideliteSegment:
    """Répartition H_{i,j} de chaque archétype selon la marque achetée (colonne 0 : aucune)."""

    marques: tuple[str, ...] = champ(CONSOLE)
    h: np.ndarray = champ(CONSOLE)  # (N, 1 + len(marques))


@dataclasses.dataclass(frozen=True)
class EtatMarche:
    """M01. Fidélité, demande, ventes. Unités : sièges-année."""

    fidelite: Mapping[str, FideliteSegment] = champ(CONSOLE)  # segment -> H
    demande: Mapping[str, Mapping[str, Mapping[str, float]]] = champ(CONSOLE)  # marque -> segment -> canal -> D
    # marque -> segment -> canal -> Q. Console : le découpage par segment ne s'obtient que par les panels (M09 E2).
    ventes: Mapping[str, Mapping[str, Mapping[str, float]]] = champ(CONSOLE)
    ventes_perdues: Mapping[str, float] = champ(PRIVE)  # marque -> L
    reports_recus: Mapping[str, float] = champ(CONSOLE)  # marque -> ventes issues du second choix
    prix_payes: Mapping[str, float] = champ(CONSOLE)  # segment -> p̄ (prix client moyen payé)
    ventes_canal: Mapping[str, Mapping[str, float]] = champ(PRIVE, default_factory=dict)  # marque -> canal -> Q


@dataclasses.dataclass(frozen=True)
class CompteResultat:
    """Compte de résultat d'une entreprise, en centimes, dérivé du grand livre (M08 §4.2)."""

    par_marque: Mapping[str, Mapping[str, int]] = champ(PRIVE)
    division: Mapping[str, int] = champ(PRIVE)
    par_marche: Mapping[str, Mapping[str, int]] = champ(PRIVE, default_factory=dict)


@dataclasses.dataclass(frozen=True)
class EtatFinance:
    """M08."""

    chiffre_affaires: Mapping[str, int] = champ(PUBLIC)  # entreprise -> CA (centimes)
    contribution_nette: Mapping[str, int] = champ(PUBLIC)  # entreprise -> CN (centimes)
    comptes: Mapping[str, CompteResultat] = champ(PRIVE)
    budget_courant: Mapping[str, int] = champ(PRIVE)  # B_t
    budget_suivant: Mapping[str, int] = champ(PRIVE)  # B_{t+1} hors prêts (clip(β_B · CN))
    ventes_valeur: Mapping[str, int] = champ(PUBLIC, default_factory=dict)  # ventes au prix client p (1 − δ_c), centimes
    ca_reference: Mapping[str, int] = champ(PUBLIC, default_factory=dict)  # CA_{f,0} (centimes), base de R3
    cn_cumulee: Mapping[str, int] = champ(PUBLIC, default_factory=dict)  # Σ CN depuis t = 1 (centimes), base de R1
    indice: Mapping[str, float] = champ(PUBLIC, default_factory=dict)  # indice de performance (§4.6)
    composantes_indice: Mapping[str, Mapping[str, float]] = champ(PUBLIC, default_factory=dict)  # R1…R4 bornées
    prets: tuple[Mapping[str, Any], ...] = champ(PRIVE, default=())  # prêts accordés, avec leur échéancier


SOUS_ETATS_CLASSES = (
    EtatEnvironnement, EtatDemande, Marque, EtatPortefeuille, EtatPerceptions, EtatCommunication,
    EtatDistribution, EtatCapacite, FideliteSegment, EtatMarche, CompteResultat, EtatFinance,
)

__all__ = [
    "CONSOLE",
    "PROPRIETAIRES",
    "SOUS_ETATS_CLASSES",
    "CompteResultat",
    "EtatCapacite",
    "EtatCommunication",
    "EtatDemande",
    "EtatDistribution",
    "EtatEnvironnement",
    "EtatFinance",
    "EtatMarche",
    "EtatPerceptions",
    "EtatPortefeuille",
    "FideliteSegment",
    "Marque",
    "figer",
]
