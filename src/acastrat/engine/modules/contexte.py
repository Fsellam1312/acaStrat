"""Contexte d'exécution d'une étape et déclaration des modules (`05-graphe-causal.md` §2 et §7)."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np

from ..erreurs import ErreurPipeline
from ..etat import EtatPeriode
from ..graines import Graines
from ..registre import Registre


@dataclasses.dataclass(frozen=True)
class Declaration:
    """Un module (ou demi-module) du pipeline.

    - `etape` : position dans l'ordre canonique (0 à 14) ;
    - `ecrit` : sous-états qu'il produit (son module doit en être le propriétaire) ;
    - `lit` : sous-états **de la période courante** qu'il lit (produits à une étape antérieure).
      L'état de la période précédente est toujours lisible en entier.
    """

    code: str
    etape: int
    nom: str
    ecrit: tuple[str, ...]
    lit: tuple[str, ...]
    executer: Callable[["Contexte"], "Sortie"]
    implemente: bool = True

    @property
    def famille(self) -> str:
        return self.code.rstrip("ab")


@dataclasses.dataclass(frozen=True)
class Sortie:
    sous_etats: Mapping[str, Any] = dataclasses.field(default_factory=dict)
    ecritures: tuple[Any, ...] = ()
    decisions_appliquees: Mapping[str, Any] | None = None  # étape 0 seulement
    validations: Mapping[str, Any] | None = None  # étape 0 seulement


@dataclasses.dataclass(frozen=True)
class Contexte:
    periode: int
    precedent: EtatPeriode
    registre: Registre
    scenario: Any
    declaration: Declaration
    _courant: Mapping[str, Any]
    _generateur: Callable[[], np.random.Generator]
    graines: Graines  # pour les flux qui ne dépendent pas de la période (population)
    decisions_soumises: Mapping[str, Any] | None = None  # étape 0 seulement
    decisions: Mapping[str, Any] | None = None  # décisions appliquées (étapes ≥ 1)
    actions_console: tuple[Any, ...] = ()

    def courant(self, nom: str) -> Any:
        """Sous-état de la période courante, seulement s'il est déclaré en lecture."""
        if nom not in self.declaration.lit:
            raise ErreurPipeline(f"{self.declaration.code} lit « {nom} » sans l'avoir déclaré")
        if nom not in self._courant:
            raise ErreurPipeline(f"{self.declaration.code} lit « {nom} », qui n'a pas encore été produit")
        return self._courant[nom]

    def rng(self) -> np.random.Generator:
        """Générateur propre à (période, module)."""
        return self._generateur()


def sans_effet(contexte: Contexte) -> Sortie:
    """Module pas encore implémenté : l'état de la période précédente est reconduit."""
    return Sortie()
