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
    """Gèle récursivement dictionnaires et listes (immuabilité de l'état)."""
    if isinstance(valeur, Mapping):
        return MappingProxyType({k: figer(v) for k, v in sorted(valeur.items())})
    if isinstance(valeur, (list, tuple)):
        return tuple(figer(v) for v in valeur)
    return valeur


@dataclasses.dataclass(frozen=True)
class EtatEnvironnement:
    """M10. Indice des prix de la période et de la suivante (coûts publiés à l'avance)."""

    inflation: float = champ(PUBLIC)
    ipc: float = champ(PUBLIC)
    ipc_suivant: float = champ(PUBLIC)


@dataclasses.dataclass(frozen=True)
class Marque:
    id: str = champ(PUBLIC)
    entreprise: str = champ(PUBLIC)
    marche: str = champ(PUBLIC)
    nom: str = champ(PUBLIC)
    periode_lancement: int = champ(PUBLIC)
    statut: str = champ(PUBLIC)  # "active" | "retiree"


@dataclasses.dataclass(frozen=True)
class EtatPortefeuille:
    """M06. Marques commercialisées (les projets R&D arrivent avec l'incrément E6)."""

    marques: tuple[Marque, ...] = champ(PUBLIC)

    def actives(self, entreprise: str | None = None) -> tuple[Marque, ...]:
        return tuple(
            m for m in self.marques if m.statut == "active" and (entreprise is None or m.entreprise == entreprise)
        )


@dataclasses.dataclass(frozen=True)
class EtatDistribution:
    """M04. Effectifs commerciaux (la couverture arrive avec l'incrément E4)."""

    # marque -> canal -> ETP
    effectifs: Mapping[str, Mapping[str, int]] = champ(PRIVE)
    # entreprise -> canal -> {"recrues": n, "departs": n}
    mouvements: Mapping[str, Mapping[str, Mapping[str, int]]] = champ(PRIVE)


@dataclasses.dataclass(frozen=True)
class CompteResultat:
    """Compte de résultat d'une entreprise, en centimes, dérivé du grand livre (M08 §4.2)."""

    par_marque: Mapping[str, Mapping[str, int]] = champ(PRIVE)
    division: Mapping[str, int] = champ(PRIVE)


@dataclasses.dataclass(frozen=True)
class EtatFinance:
    """M08."""

    chiffre_affaires: Mapping[str, int] = champ(PUBLIC)  # entreprise -> CA (centimes)
    contribution_nette: Mapping[str, int] = champ(PUBLIC)  # entreprise -> CN (centimes)
    comptes: Mapping[str, CompteResultat] = champ(PRIVE)
    budget_courant: Mapping[str, int] = champ(PRIVE)  # B_t
    budget_suivant: Mapping[str, int] = champ(PRIVE)  # B_{t+1}


SOUS_ETATS_CLASSES = (EtatEnvironnement, Marque, EtatPortefeuille, EtatDistribution, CompteResultat, EtatFinance)

__all__ = [
    "CONSOLE",
    "PROPRIETAIRES",
    "CompteResultat",
    "EtatDistribution",
    "EtatEnvironnement",
    "EtatFinance",
    "EtatPortefeuille",
    "Marque",
    "SOUS_ETATS_CLASSES",
    "figer",
]
