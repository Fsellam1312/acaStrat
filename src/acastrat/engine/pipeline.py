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
from .etat import (
    DecisionsAppliquees,
    EtatFinance,
    EtatPeriode,
    EtatPortefeuille,
    Marque,
    figer,
)
from .graines import Graines
from .modules import DECLARATIONS, Contexte, Declaration
from .modules.communs import marche_du_segment, par_segment
from .modules.m01_choix import DonneesMarche, marche_initial, v0_offre_reference
from .modules.m02_perceptions import perceptions_initiales
from .modules.m03_communication import calculer as communication_calculee
from .modules.m03_communication import plans_depuis_formulaires
from .modules.m04_distribution import calculer as distribution_calculee
from .modules.m04_distribution import couts_digitaux
from .modules.m05_demande import ancre_v0, demande_initiale
from .modules.m06_rd import projets_initiaux, statut_conformite
from .modules.m07_capacite import etat_initial as capacite_initiale
from .modules.m08_finance import chiffre_affaires_initial
from .modules.m10_environnement import environnement_initial
from .monnaie import en_centimes
from .registre import Registre
from .scenario import Scenario


def etat_initial(scenario: Scenario, registre: Registre, graines: Graines) -> EtatPeriode:
    """État de la période 0 (`registre` : registre de la partie, surcharges appliquées).

    Le marché de la période 0 est à l'équilibre de l'offre initiale : V0 est calibré sur la
    pénétration de référence de chaque segment et la fidélité H est la distribution stationnaire.
    """
    projets, projet_de_base = projets_initiaux(registre, scenario.marques)
    marques = tuple(
        Marque(id=m.id, entreprise=m.entreprise, marche=m.marche, nom=m.nom, periode_lancement=0,
               statut="active", attributs=figer(dict(m.attributs)), intensite_base=m.intensite_base,
               projet=projet_de_base[m.id])
        for m in scenario.marques
    )
    env = environnement_initial(registre)
    portefeuille = EtatPortefeuille(marques=marques, projets=tuple(projets),
                                    non_conformes=figer(statut_conformite(marques, env.evenements)))
    appliquees = {}
    for f in scenario.ids_entreprises():
        formulaires = normaliser(scenario.decisions_initiales[f], f, scenario.marques_de(f), registre)
        appliquees[f] = DecisionsAppliquees(formulaires=figer(formulaires), engagements=())
    formulaires = {f: d.formulaires for f, d in appliquees.items()}
    ids = scenario.ids_entreprises()

    demande0 = demande_initiale(registre, env)
    prix = {b: mix["prix"] for f in formulaires.values() for b, mix in f["mix"].items()}
    perceptions = perceptions_initiales(registre, portefeuille, env, demande0.population, prix)
    communication = communication_calculee(
        registre,
        portefeuille,
        plans_depuis_formulaires(registre, list(formulaires.values()), portefeuille, demande0.population, env.ipc),
        demande0.population,
        env.ipc,
        None,
        {},
        notoriete_initiale={m.id: dict(m.notoriete) for m in scenario.marques},
    )
    distribution = distribution_calculee(
        registre,
        formulaires,
        portefeuille,
        demande0.population,
        communication.pression,
        couts_digitaux(registre, communication, sorted(registre.monde["marches"]), env.ipc),
        None,
        {},
        None,
    )
    capacite = capacite_initiale(registre, scenario, formulaires, portefeuille, env)

    marques_par_marche: dict[str, list[str]] = {}
    for m in sorted(marques, key=lambda m: m.id):
        marques_par_marche.setdefault(m.marche, []).append(m.id)
    donnees = DonneesMarche(
        registre=registre,
        graines=graines,
        env=env,
        v0={},
        potentiel=demande0.potentiel,
        marques_par_marche=marques_par_marche,
        perceptions=perceptions.perceptions,
        prix=prix,
        notoriete=communication.notoriete,
        activation=communication.activation,
        couverture=distribution.couverture,
        reussite_client=frozenset(),
        ecart_promesse={},
    )
    penetration = {
        s: float(par_segment(registre, "m05.penetration_reference", s))
        for s, p in demande0.potentiel.items()
        if p > 0 and marques_par_marche.get(marche_du_segment(registre, s))
    }
    marche, v0 = marche_initial(donnees, penetration)
    for s in sorted(demande0.population):  # marchés émergents : V0 ancré sur une offre de référence (D28)
        m = marche_du_segment(registre, s)
        if s not in v0 and s in env.ideaux and not marques_par_marche.get(m):
            v0[s] = v0_offre_reference(registre, graines, env, m, s, float(par_segment(registre, "m05.penetration_reference", s)))
    demande = demande_initiale(registre, env, {s: ancre_v0(registre, s, v, env) for s, v in v0.items()})

    ca0 = chiffre_affaires_initial(portefeuille, marche, distribution)
    sous_etats = {
        "env": env,
        "demande": demande,
        "portefeuille": portefeuille,
        "perceptions": perceptions,
        "communication": communication,
        "distribution": distribution,
        "capacite": capacite,
        "marche": marche,
        "finance": EtatFinance(
            chiffre_affaires=figer({f: ca0.get(f, 0) for f in ids}),
            contribution_nette=figer({f: 0 for f in ids}),
            comptes=figer({}),
            budget_courant=figer({}),
            budget_suivant=figer({f: en_centimes(scenario.budget_initial[f]) for f in ids}),
            ca_reference=figer({f: ca0.get(f, 0) for f in ids}),
            cn_cumulee=figer({f: 0 for f in ids}),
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
            graines=graines,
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
    actions_console: Mapping[int, Sequence[Any]] | None = None,
) -> list[EtatPeriode]:
    """Période 0 puis `nb_periodes` périodes. `registre` : registre de la partie (surcharges appliquées).
    `actions_console` : période -> actions de l'enseignant (prêts…)."""
    decisions = decisions or {}
    actions_console = actions_console or {}
    graines = Graines(graine)
    etats = [etat_initial(scenario, registre, graines)]
    for t in range(1, nb_periodes + 1):
        etats.append(simuler_periode(etats[-1], decisions.get(t, {}), scenario, registre, graines, actions_console.get(t, ())))
    return etats
