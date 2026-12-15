"""Rejeu contrefactuel pur d'une période (M09 §6, M11 §4.2).

Une période est recalculée à partir de l'état de la période précédente, avec des décisions
et un environnement éventuellement modifiés : copie de l'état, mêmes graines (nombres
aléatoires communs), aucune persistance. Les décisions « réelles » d'une période sont ses
décisions appliquées (après écrêtages et coupes) ; resoumises, elles redonnent la période
à l'identique.
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .decisions.schema import _degeler, reconduction
from .etat import EtatPeriode
from .graines import Graines
from .modules import DECLARATIONS, Declaration, Sortie
from .modules.m06_rd import EN_COURS
from .pipeline import simuler_periode
from .registre import Registre

# Modificateur des décisions appliquées : (entreprise -> DecisionsAppliquees) -> même structure.
Modificateur = Callable[[Mapping[str, Any]], Mapping[str, Any]]


def decisions_reelles(etat: EtatPeriode) -> dict[str, dict[str, Any]]:
    """Décisions appliquées de la période, sous forme de jeux soumissibles."""
    return {f: _degeler(d.formulaires) for f, d in etat.decisions_appliquees.items()}


def decisions_reconduites(precedent: EtatPeriode, part_recherche_max: float | None = None) -> dict[str, dict[str, Any]]:
    """Jeux par défaut de chaque entreprise (reconduction des décisions nominales de la période précédente).

    `part_recherche_max` : plafond appliqué comme le fait le contrôle de l'étape 0 pour un jeu non soumis.
    """
    en_cours = {p.id for p in precedent.sous_etat("portefeuille").projets if p.statut == EN_COURS}
    return {f: reconduction(d.formulaires, en_cours, part_recherche_max) for f, d in precedent.decisions_appliquees.items()}


def _env_fige(ctx: Any) -> Sortie:
    return Sortie(sous_etats={"env": ctx.precedent.sous_etat("env")})


def declarations_de_rejeu(env_fige: bool = False, modificateur: Modificateur | None = None) -> tuple[Declaration, ...]:
    """Pipeline des étapes 0 à 11 (M09, M11 et M12 n'interviennent pas dans un rejeu)."""
    sortie = []
    for d in DECLARATIONS:
        if d.etape > 11:
            break
        if d.code == "M10" and env_fige:
            d = dataclasses.replace(d, executer=_env_fige)
        if d.etape == 0:
            d = dataclasses.replace(d, executer=functools.partial(d.executer, rejeu=True))
        if d.etape == 0 and modificateur is not None:
            original = d.executer

            def executer(ctx: Any, original: Callable = original) -> Sortie:
                s = original(ctx)
                return dataclasses.replace(s, decisions_appliquees=modificateur(s.decisions_appliquees))

            d = dataclasses.replace(d, executer=executer)
        sortie.append(d)
    return tuple(sortie)


def rejouer(
    precedent: EtatPeriode,
    soumises: Mapping[str, Any],
    scenario: Any,
    registre: Registre,
    graines: Graines,
    actions_console: Sequence[Any] = (),
    env_fige: bool = False,
    modificateur: Modificateur | None = None,
) -> EtatPeriode:
    """Recalcule la période `precedent.periode + 1` sans rien persister."""
    return simuler_periode(
        precedent, soumises, scenario, registre, graines, actions_console, declarations_de_rejeu(env_fige, modificateur)
    )
