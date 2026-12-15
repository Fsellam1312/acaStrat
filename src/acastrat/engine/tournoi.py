"""Parties avec entreprises virtuelles et tournois (M12 §6, incrément E9).

`jouer_partie` enchaîne les périodes : à chaque période t, chaque bot reçoit **sa** vue 𝓘_{f,t} (construite
par M11 à partir des étiquettes de visibilité) et les règles publiques, et décide pour t+1. Les décisions de
toutes les entreprises sont fixées avant la simulation de la période : un bot ne voit jamais les décisions
courantes des autres. Chaque jeu de décisions d'un bot passe d'abord le contrôle de l'étape 0 (mêmes
validateurs qu'une équipe) ; un rejet est une erreur de bot, journalisée, et le jeu est remplacé par la
reconduction (§4.5).

Mode tournoi : ni coach, ni décomposition causale, ni rapports formatés. Les études sont calculées une
seule fois par partie (syndication, cache de `Historique`).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import Any

from .bots import ConfigBot, DecisionBot, aleatoire, decider, reconduction
from .erreurs import ErreurDecision
from .graines import Graines
from .modules import DECLARATIONS, Contexte
from .modules import m09_etudes as m09
from .modules import m11_rapports as m11
from .modules.m08_finance import indice_final
from .pipeline import etat_initial, simuler_periode
from .registre import Registre
from .vues import VueEquipe, regles_publiques, vue_privee, vue_publique

RECONDUCTION, ALEATOIRE = "reconduction", "aleatoire"
Place = ConfigBot | str | None  # None : équipe humaine (décisions fournies) ; "reconduction" ; "aleatoire"


def controler_decisions(precedent: Any, entreprise: str, brut: Mapping[str, Any], scenario: Any, registre: Registre,
                        graines: Graines, actions_console: Sequence[Any] = (), detail: bool = False) -> tuple[ErreurDecision | None, Any]:
    """Contrôle de l'étape 0 d'un seul jeu de décisions (bouton « Vérifier » du formulaire) : (erreur, validation).
    Avec `detail`, la validation est accompagnée des décisions appliquées (engagements après coupes)."""
    d = next(x for x in DECLARATIONS if x.etape == 0)
    periode = precedent.periode + 1
    ctx = Contexte(
        periode=periode, precedent=precedent, registre=registre, scenario=scenario, declaration=d,
        _courant=MappingProxyType({}), _generateur=lambda: graines.generateur(periode, d.code), graines=graines,
        decisions_soumises=MappingProxyType({entreprise: brut}), decisions=None, actions_console=tuple(actions_console),
    )
    try:
        sortie = d.executer(ctx)
    except ErreurDecision as exc:
        return exc, None
    if detail:
        return None, (sortie.validations[entreprise], sortie.decisions_appliquees[entreprise])
    return None, sortie.validations[entreprise]


class SuiviVues:
    """Vues 𝓘_{f,t} construites au fil de la partie : chaque composant n'est calculé qu'une fois."""

    def __init__(self, scenario: Any, registre: Registre, graines: Graines, actions_console: Mapping[int, Sequence[Any]]):
        self.scenario, self.registre, self.graines = scenario, registre, graines
        self.actions_console = actions_console
        self.etats: list[Any] = []
        self.cache: dict[Any, Any] = {}
        self.publiques: list[Any] = []
        self.actualites: list[Any] = []
        self.privees: dict[str, list[Any]] = {}
        self.rapports: dict[str, list[Any]] = {}
        self.etudes: dict[str, list[Any]] = {}

    def historique(self) -> m09.Historique:
        return m09.Historique(self.scenario, self.registre, self.graines, self.etats, self.actions_console, cache=self.cache)

    def ajouter(self, etat: Any) -> None:
        self.etats.append(etat)
        h = self.historique()
        t = etat.periode
        self.publiques.append(vue_publique(etat))
        self.actualites.append(m11.actualites(h, t))
        for f in self.scenario.ids_entreprises():
            self.privees.setdefault(f, []).append(vue_privee(etat, f))
            self.rapports.setdefault(f, []).append(m11.rapport_entreprise(h, f, t))
            self.etudes.setdefault(f, []).append(tuple(m09.etudes_livrees(h, f, t)))

    def vue(self, f: str, journal: Mapping[int, Any] | None = None) -> VueEquipe:
        t = len(self.etats) - 1
        return VueEquipe(f, t, tuple(self.publiques), tuple(self.privees[f]), tuple(self.actualites), tuple(self.rapports[f]),
                         tuple(self.etudes[f]), (None,) * (t + 1), dict(journal or {}))


@dataclasses.dataclass
class ResultatPartie:
    graine: int
    places: Mapping[str, Place]
    etats: list[Any]
    decisions_bots: dict[int, dict[str, DecisionBot]]
    rejets: list[dict[str, Any]]
    corrections: list[dict[str, Any]]  # prix relevés après vérification du formulaire (prix minimal affiché)
    journal: dict[int, dict[str, Any]]
    soumises: dict[int, dict[str, Any]]  # décisions soumises au moteur (bots compris) : rejouables sans les bots
    final: dict[str, dict[str, Any]]

    def classement(self) -> list[str]:
        return sorted(self.final, key=lambda f: (-self.final[f]["indice"], f))


def decision_de_bot(place: Place, vue: VueEquipe, regles: Any) -> DecisionBot:
    if place == RECONDUCTION:
        return reconduction(vue)
    if place == ALEATOIRE:
        return aleatoire(vue, regles, graine=0)
    if isinstance(place, str) and place.startswith(ALEATOIRE + ":"):
        return aleatoire(vue, regles, graine=int(place.split(":", 1)[1]))
    if isinstance(place, ConfigBot):
        return decider(vue, regles, place)
    raise ValueError(f"place inconnue : {place!r}")


@dataclasses.dataclass
class TourDesBots:
    """Décisions des bots pour la période suivant le dernier état suivi."""

    decisions: dict[str, DecisionBot]
    soumises: dict[str, Any]  # jeux acceptés par le contrôle de l'étape 0
    journal: dict[str, Any]
    rejets: list[dict[str, Any]]
    corrections: list[dict[str, Any]]


def decisions_des_bots(suivi: SuiviVues, places: Mapping[str, Place], regles: Any, journal: Mapping[int, Mapping[str, Any]],
                       actions_console: Sequence[Any] = ()) -> TourDesBots:
    """Chaque bot décide pour t = dernier état + 1 à partir de sa seule vue ; son jeu passe le contrôle de l'étape 0
    (prix relevé au prix minimal affiché, comme une équipe) ; un jeu rejeté est remplacé par la reconduction."""
    precedent = suivi.etats[-1]
    t = precedent.periode + 1
    tour = TourDesBots({}, {}, {}, [], [])
    for f in suivi.scenario.ids_entreprises():
        place = places.get(f)
        if place is None:
            continue
        vue = suivi.vue(f, {p: j[f] for p, j in journal.items() if f in j})
        d = decision_de_bot(place, vue, regles)
        tour.decisions[f] = d
        if not d.decisions:
            continue  # reconduction par le moteur
        erreur, _ = controler_decisions(precedent, f, d.decisions, suivi.scenario, suivi.registre, suivi.graines, actions_console)
        essais = 0
        while erreur is not None and "prix_minimal" in erreur.details and essais < 5:
            # comme une équipe : le formulaire affiche le prix minimal, le bot relève son prix et revérifie
            marque = erreur.chemin.split(".")[1]
            d.decisions["mix"][marque]["prix"] = round(erreur.details["prix_minimal"] * 1.01 + 0.01, 2)
            tour.corrections.append({"periode": t, "entreprise": f, "marque": marque, "prix": d.decisions["mix"][marque]["prix"]})
            erreur, _ = controler_decisions(precedent, f, d.decisions, suivi.scenario, suivi.registre, suivi.graines, actions_console)
            essais += 1
        if erreur is not None:
            tour.rejets.append({"periode": t, "entreprise": f, "chemin": erreur.chemin, "message": str(erreur)})
            continue  # jeu rejeté : reconduction
        tour.soumises[f] = d.decisions
        tour.journal[f] = d.journal
    return tour


def jouer_partie(
    scenario: Any,
    registre: Registre,
    graine: int,
    nb_periodes: int,
    places: Mapping[str, Place],
    decisions: Mapping[int, Mapping[str, Any]] | None = None,
    actions_console: Mapping[int, Sequence[Any]] | None = None,
    rappel: Callable[[int, Mapping[str, Any]], Mapping[str, Any]] | None = None,
) -> ResultatPartie:
    """Joue une partie. `places` : entreprise -> ConfigBot, "reconduction", "aleatoire[:graine]" ou None
    (équipe humaine : `decisions[t][f]`, ou reconduction si absente). `rappel(t, soumises)` peut modifier les
    décisions soumises de la période t avant la simulation (scénarios de test)."""
    decisions = decisions or {}
    actions_console = actions_console or {}
    graines = Graines(graine)
    regles = regles_publiques(registre)
    for place in places.values():
        if isinstance(place, ConfigBot):
            place.verifier(regles)
    suivi = SuiviVues(scenario, registre, graines, actions_console)
    suivi.ajouter(etat_initial(scenario, registre, graines))
    journal: dict[int, dict[str, Any]] = {}
    decisions_bots: dict[int, dict[str, DecisionBot]] = {}
    rejets: list[dict[str, Any]] = []
    corrections: list[dict[str, Any]] = []
    soumises_par_periode: dict[int, dict[str, Any]] = {}
    for t in range(1, nb_periodes + 1):
        precedent = suivi.etats[-1]
        soumises: dict[str, Any] = dict(decisions.get(t, {}))
        tour = decisions_des_bots(suivi, places, regles, journal, actions_console.get(t, ()))
        decisions_bots[t] = tour.decisions
        rejets += tour.rejets
        corrections += tour.corrections
        soumises.update(tour.soumises)
        if tour.journal:
            journal.setdefault(t, {}).update(tour.journal)
        if rappel is not None:
            soumises = dict(rappel(t, soumises))
        soumises_par_periode[t] = soumises
        suivi.ajouter(simuler_periode(precedent, soumises, scenario, registre, graines, actions_console.get(t, ())))
    final = indice_final(registre, scenario, suivi.etats) if nb_periodes >= 1 else {}
    return ResultatPartie(graine, dict(places), suivi.etats, decisions_bots, rejets, corrections, journal, soumises_par_periode, final)
