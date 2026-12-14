"""Enchaînement des étapes d'une période (`05-graphe-causal.md` §2, `09-architecture.md`).

`simuler_periode` est une fonction pure : même état précédent, mêmes décisions,
même registre, même graine → même état, à l'octet près (dans une même version
empaquetée du moteur).

Règles appliquées à chaque étape :
- le module ne voit, de la période courante, que les sous-états qu'il déclare lire ;
- il ne peut produire que les sous-états qu'il déclare écrire ;
- un sous-état qu'il n'a pas produit est reconduit depuis la période précédente.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any

from .decisions import normaliser
from .erreurs import ErreurPipeline
from .etat import DecisionsAppliquees, EtatDistribution, EtatFinance, EtatPeriode, EtatPortefeuille, Marque, figer
from .graines import Graines
from .modules import DECLARATIONS, Contexte, Declaration
from .modules.m04_distribution import effectifs_depuis_decisions
from .modules.m10_environnement import environnement_initial
from .monnaie import en_centimes
from .registre import Registre
from .scenario import Scenario


def etat_initial(scenario: Scenario, registre: Registre) -> EtatPeriode:
    """État de la période 0 (`registre` : registre de la partie, surcharges appliquées)."""
    marques = tuple(
        Marque(id=m.id, entreprise=m.entreprise, marche=m.marche, nom=m.nom, periode_lancement=0, statut="active")
        for m in scenario.marques
    )
    appliquees = {}
    for f in scenario.ids_entreprises():
        formulaires = normaliser(scenario.decisions_initiales[f], f, scenario.marques_de(f), registre)
        appliquees[f] = DecisionsAppliquees(formulaires=figer(formulaires), engagements=())
    effectifs = effectifs_depuis_decisions({f: d.formulaires for f, d in appliquees.items()})
    ids = scenario.ids_entreprises()
    sous_etats = {
        "env": environnement_initial(registre),
        "portefeuille": EtatPortefeuille(marques=marques),
        "distribution": EtatDistribution(effectifs=figer(effectifs), mouvements=figer({})),
        "finance": EtatFinance(
            chiffre_affaires=figer({f: 0 for f in ids}),
            contribution_nette=figer({f: 0 for f in ids}),
            comptes=figer({}),
            budget_courant=figer({}),
            budget_suivant=figer({f: en_centimes(scenario.budget_initial[f]) for f in ids}),
        ),
    }
    return EtatPeriode(
        periode=0,
        sous_etats=figer(sous_etats),
        decisions_appliquees=figer(appliquees),
        validations=figer({}),
        ecritures=(),
    )


def _verifier_sortie(d: Declaration, sortie: Any, entreprises: Sequence[str]) -> None:
    hors_declaration = set(sortie.sous_etats) - set(d.ecrit)
    if hors_declaration:
        raise ErreurPipeline(f"{d.code} produit des sous-états non déclarés : {sorted(hors_declaration)}")
    if d.etape == 0:
        if sortie.decisions_appliquees is None or set(sortie.decisions_appliquees) != set(entreprises):
            raise ErreurPipeline("l'étape 0 doit produire les décisions appliquées de chaque entreprise")
    elif sortie.decisions_appliquees is not None or sortie.validations is not None:
        raise ErreurPipeline(f"{d.code} ne peut pas modifier les décisions (réservé à l'étape 0)")


def simuler_periode(
    precedent: EtatPeriode,
    decisions_soumises: Mapping[str, Any],
    scenario: Scenario,
    registre: Registre,
    graines: Graines,
    actions_console: Sequence[Any] = (),
    declarations: Sequence[Declaration] = DECLARATIONS,
) -> EtatPeriode:
    """Calcule la période `precedent.periode + 1`.

    `decisions_soumises` : entreprise -> jeu de décisions brut ; une entreprise absente
    reçoit le jeu par défaut (reconduction).
    """
    periode = precedent.periode + 1
    entreprises = scenario.ids_entreprises()
    inconnues = set(decisions_soumises) - set(entreprises)
    if inconnues:
        raise ErreurPipeline(f"décisions d'entreprises inconnues : {sorted(inconnues)}")

    courant: dict[str, Any] = {}
    ecritures: list[Any] = []
    appliquees: Mapping[str, DecisionsAppliquees] | None = None
    validations: Mapping[str, Any] = {}
    for d in declarations:
        ctx = Contexte(
            periode=periode,
            precedent=precedent,
            registre=registre,
            scenario=scenario,
            declaration=d,
            _courant=MappingProxyType(dict(courant)),
            _generateur=lambda code=d.code: graines.generateur(periode, code),
            decisions_soumises=MappingProxyType(dict(decisions_soumises)) if d.etape == 0 else None,
            decisions=appliquees,
            actions_console=tuple(actions_console),
        )
        sortie = d.executer(ctx)
        _verifier_sortie(d, sortie, entreprises)
        if d.etape == 0:
            appliquees = MappingProxyType(dict(sortie.decisions_appliquees))
            validations = sortie.validations or {}
        for nom in d.ecrit:
            if nom in sortie.sous_etats:
                courant[nom] = sortie.sous_etats[nom]
            elif nom not in courant and nom in precedent.sous_etats:
                courant[nom] = precedent.sous_etats[nom]  # module non implémenté : reconduction
        ecritures.extend(sortie.ecritures)

    for nom, valeur in precedent.sous_etats.items():
        courant.setdefault(nom, valeur)
    return EtatPeriode(
        periode=periode,
        sous_etats=figer(courant),
        decisions_appliquees=figer(dict(appliquees or {})),
        validations=figer(dict(validations)),
        ecritures=tuple(ecritures),
    )


def simuler_partie(
    scenario: Scenario,
    registre: Registre,
    graine: int,
    nb_periodes: int,
    decisions: Mapping[int, Mapping[str, Any]] | None = None,
) -> list[EtatPeriode]:
    """Période 0 puis `nb_periodes` périodes. `registre` : registre de la partie (surcharges appliquées)."""
    decisions = decisions or {}
    graines = Graines(graine)
    etats = [etat_initial(scenario, registre)]
    for t in range(1, nb_periodes + 1):
        etats.append(simuler_periode(etats[-1], decisions.get(t, {}), scenario, registre, graines))
    return etats
