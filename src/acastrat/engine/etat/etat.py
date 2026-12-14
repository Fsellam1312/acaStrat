"""État complet d'une période (`08-modele-de-donnees.md` §3.2)."""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from typing import Any

from ..canonique import empreinte
from .visibilite import PRIVE, champ


@dataclasses.dataclass(frozen=True)
class LigneEngagement:
    """Dépense couverte par le budget, en centimes (M08 §4.3)."""

    categorie: str = champ(PRIVE)  # media, recherche_pub, budget_app, budget_direct, force_commerciale, recrutement, initiative, etude, rd, faisabilite
    ref: str = champ(PRIVE)
    marque: str | None = champ(PRIVE)
    montant: int = champ(PRIVE)
    ordre: int = champ(PRIVE)  # ordre de saisie (coupes « de la dernière à la première »)


@dataclasses.dataclass(frozen=True)
class RapportValidation:
    """Résultat de l'étape 0 pour une entreprise : écrêtages, coupes, dépassements."""

    entreprise: str = champ(PRIVE)
    decisions_par_defaut: bool = champ(PRIVE)
    budget: int = champ(PRIVE)
    engagements_avant: int = champ(PRIVE)
    engagements_apres: int = champ(PRIVE)
    ecretages: tuple[Mapping[str, Any], ...] = champ(PRIVE)
    coupes: tuple[Mapping[str, Any], ...] = champ(PRIVE)
    depassement_force_commerciale: int = champ(PRIVE)


@dataclasses.dataclass(frozen=True)
class DecisionsAppliquees:
    """Décisions d'une entreprise après l'étape 0 : formulaires (en euros) et engagements (en centimes)."""

    formulaires: Mapping[str, Any] = champ(PRIVE)
    engagements: tuple[LigneEngagement, ...] = champ(PRIVE)


@dataclasses.dataclass(frozen=True)
class EtatPeriode:
    periode: int = champ("public")
    sous_etats: Mapping[str, Any] = champ("public")  # visibilité portée par les champs de chaque sous-état
    decisions_appliquees: Mapping[str, DecisionsAppliquees] = champ(PRIVE)
    validations: Mapping[str, RapportValidation] = champ(PRIVE)
    ecritures: tuple[Any, ...] = champ(PRIVE)

    def sous_etat(self, nom: str) -> Any:
        try:
            return self.sous_etats[nom]
        except KeyError:
            raise KeyError(f"sous-état absent de la période {self.periode} : {nom}") from None

    def empreinte(self) -> str:
        return empreinte(self)
