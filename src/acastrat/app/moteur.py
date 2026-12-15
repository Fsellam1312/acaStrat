"""Service moteur du serveur (ADR-001, ADR-004, ADR-009).

Les fonctions `w_*` s'exécutent dans le processus de calcul (un seul processus, démarrage « spawn ») : le serveur
reste réactif pendant une simulation. Elles ne lisent ni la base ni aucun fichier : elles reçoivent la configuration
de la session et l'historique des décisions, et renvoient des résultats sérialisables en JSON que le serveur écrit.

La partie en cours est gardée en mémoire du processus de calcul (`_PARTIES`). Si elle manque (redémarrage) ou ne
correspond pas à l'historique fourni, elle est reconstruite en rejouant les décisions enregistrées, bots compris
(le rejeu n'appelle pas les bots), et chaque empreinte d'état est comparée à celle de la base.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from typing import Any

import yaml

from ..engine import scenario as module_scenario
from ..engine.bots import ConfigBot
from ..engine.canonique import en_canonique
from ..engine.decisions.schema import ETUDES, ETUDES_RENFORCABLES
from ..engine.erreurs import ErreurDecision, ErreurMoteur
from ..engine.graines import Graines
from ..engine.modules import m11_rapports as m11
from ..engine.modules.m08_finance import indice_final
from ..engine.modules.m09_etudes import NOMS as NOMS_ETUDES
from ..engine.pipeline import etat_initial, simuler_periode
from ..engine.registre import Registre
from ..engine.tournoi import SuiviVues, controler_decisions, decisions_des_bots
from ..engine.vues import regles_publiques
from ..outils.classeur_decisions import formulaire
from ..outils.equipes import contenu_equipe
from ..outils.tournoi import lire_place
from . import console_moteur


class ErreurHistorique(ErreurMoteur):
    """Le rejeu des décisions enregistrées ne redonne pas les états enregistrés."""


def charger(registre_texte: str, scenario_texte: str) -> tuple[Any, Registre]:
    base = Registre.depuis_texte(registre_texte)
    try:
        brut = yaml.safe_load(scenario_texte)
    except yaml.YAMLError as exc:
        raise ErreurMoteur(f"scénario illisible : {exc}") from exc
    scenario = module_scenario.depuis_dict(brut, base)
    return scenario, scenario.registre(base)


class PartieMoteur:
    """Partie en cours : états 0..t, vues, journal ; décisions des bots et simulation de la période suivante."""

    def __init__(self, cfg: Mapping[str, Any]):
        self.cfg = dict(cfg)
        self.scenario, self.registre = charger(cfg["registre"], cfg["scenario"])
        self.graines = Graines(int(cfg["graine"]))
        self.places = {f: lire_place(v) for f, v in cfg["places"].items()}
        inconnues = set(self.places) - set(self.scenario.ids_entreprises())
        if inconnues:
            raise ErreurMoteur(f"entreprise(s) inconnue(s) : {sorted(inconnues)}")
        self.regles = regles_publiques(self.registre)
        for p in self.places.values():
            if isinstance(p, ConfigBot):
                p.verifier(self.regles)
        self.console: dict[int, list[Any]] = {}
        self.journal: dict[int, dict[str, Any]] = {}
        self.suivi = SuiviVues(self.scenario, self.registre, self.graines, self.console)
        self.suivi.ajouter(etat_initial(self.scenario, self.registre, self.graines))

    @property
    def t(self) -> int:
        return self.suivi.etats[-1].periode

    def humains(self) -> list[str]:
        return [f for f in self.scenario.ids_entreprises() if self.places.get(f) is None]

    def noms(self) -> dict[str, str]:
        return {e.id: getattr(e, "nom", e.id) for e in self.scenario.entreprises}

    def empreintes(self) -> list[str]:
        return [e.empreinte() for e in self.suivi.etats]

    # -- rejeu ------------------------------------------------------------------------------
    def rejouer(self, periode: Mapping[str, Any]) -> None:
        t = self.t + 1
        self.console[t] = list(periode["console"])
        if periode["journal"]:
            self.journal[t] = dict(periode["journal"])
        etat = simuler_periode(self.suivi.etats[-1], periode["soumises"], self.scenario, self.registre, self.graines, self.console[t])
        if periode.get("empreinte") and etat.empreinte() != periode["empreinte"]:
            raise ErreurHistorique(f"période {t} : l'état recalculé ne correspond pas à l'état enregistré")
        self.suivi.ajouter(etat)

    # -- période suivante -------------------------------------------------------------------
    def simuler(self, humaines: Mapping[str, Any], journal_humains: Mapping[str, Any], console_t: Sequence[Any]) -> dict[str, Any]:
        t = self.t + 1
        tour = decisions_des_bots(self.suivi, self.places, self.regles, self.journal, console_t)
        soumises = {**{f: d for f, d in humaines.items() if d is not None}, **tour.soumises}
        journal_t = {**journal_humains, **tour.journal}
        self.console[t] = list(console_t)
        try:
            etat = simuler_periode(self.suivi.etats[-1], soumises, self.scenario, self.registre, self.graines, self.console[t])
        except ErreurMoteur:
            del self.console[t]
            raise
        if journal_t:
            self.journal[t] = journal_t
        self.suivi.ajouter(etat)
        bots = {f: {"libelle": getattr(self.places[f], "libelle", str(self.places[f])), "raisonnement": list(d.raisonnement)}
                for f, d in tour.decisions.items()}
        return {
            "soumises": en_canonique(soumises),
            "origines": {f: ("bot" if f in tour.soumises else "equipe") for f in soumises},
            "journal": en_canonique(journal_t),
            "console_bots": {"bots": bots, "rejets": tour.rejets, "corrections": tour.corrections},
        }

    # -- sorties ------------------------------------------------------------------------------
    def sorties(self, t: int) -> tuple[dict[str, Any], dict[str, Any]]:
        """Sorties de la période t pour chaque entreprise (vue d'équipe) et décomposition exacte (console)."""
        h = self.suivi.historique()
        alpha = float(self.registre.valeur("m11.alpha_intervalle"))
        rejeux = m11.Rejeux(h, t) if t >= 1 else None
        sorties, exactes = {}, {}
        for f in self.scenario.ids_entreprises():
            d = m11.decomposition(h, f, t, rejeux) if rejeux is not None else None
            jf = {p: j[f] for p, j in self.journal.items() if f in j}
            vue = m11.vue_equipe(h, f, t, jf, {t: d} if d is not None else {})
            sorties[f] = en_canonique(contenu_equipe(h, vue, alpha))
            exactes[f] = en_canonique(d)
        return sorties, exactes

    def formulaires(self) -> dict[str, Any]:
        return {f: formulaire_json(formulaire(self.suivi.etats[-1], f, self.registre, self.scenario), self.registre) for f in self.humains()}

    def verifier(self, entreprise: str, decisions: Mapping[str, Any], console_t: Sequence[Any]) -> dict[str, Any]:
        erreur, resultat = controler_decisions(self.suivi.etats[-1], entreprise, decisions, self.scenario, self.registre,
                                               self.graines, console_t, detail=True)
        if erreur is not None:
            return {"ok": False, "erreur": {"chemin": erreur.chemin, "message": erreur.message, "details": en_canonique(erreur.details)},
                    "validation": None}
        validation, appliquees = resultat
        return {"ok": True, "erreur": None, "validation": validation_json(validation, appliquees.engagements)}


def validation_json(v: Any, engagements: Sequence[Any] = ()) -> dict[str, Any]:
    """Rapport de l'étape 0 en euros ; `engagements` (lignes après coupes) donne le détail par catégorie."""
    par_categorie: dict[str, int] = {}
    for ligne in engagements:
        par_categorie[ligne.categorie] = par_categorie.get(ligne.categorie, 0) + ligne.montant
    return {
        "budget": v.budget / 100, "engagements_avant": v.engagements_avant / 100, "engagements_apres": v.engagements_apres / 100,
        "ecretages": en_canonique(v.ecretages),
        "coupes": [dict(en_canonique(c), montant=c["montant"] / 100) for c in v.coupes],
        "depassement_force_commerciale": v.depassement_force_commerciale / 100,
        "engagements": {k: x / 100 for k, x in sorted(par_categorie.items())},
    }


def formulaire_json(f: Any, registre: Registre) -> dict[str, Any]:
    """Aide du formulaire de décisions d'une équipe (ce que l'interface affiche à côté des champs)."""
    monde = registre.monde

    def projet(p: Any) -> dict[str, Any]:
        return {"id": p.id, "nom": p.nom, "marche": p.marche, "depense": p.depense / 100, "attributs": dict(p.attributs),
                "periode_creation": p.periode_creation, "periode_achevement": p.periode_achevement}

    types_initiatives = sorted({k.split(".")[2] for k in registre.cles() if k.startswith("m03.initiatives.")} - {"couts"})
    return en_canonique({
        "entreprise": f.entreprise, "nom_entreprise": f.nom_entreprise, "periode": f.periode, "budget": f.budget,
        "variation_max": f.variation_max, "ipc": f.ipc, "facteur_renforce": f.facteur_renforce,
        "marques": [{"id": b, "marche": k, "nom": n, "prix_precedent": f.prix_precedent.get(b), "prix_minimal": f.prix_minimal.get(b),
                     "effectifs": f.effectifs.get(b, {})} for b, (k, n) in sorted(f.marques.items())],
        "prochaines_marques": f.prochaines_marques, "prochains_projets": f.prochains_projets,
        "projets_en_cours": [projet(p) for p in f.projets_en_cours], "projets_acheves": [projet(p) for p in f.projets_acheves],
        "etudes": [{"type": e, "nom": NOMS_ETUDES[e], "marche": k, "prix": f.prix_etudes.get((e, k)), "renforcable": e in ETUDES_RENFORCABLES}
                   for e in ETUDES for k in monde["marches"]],
        "initiatives": [{"type": t, "cout": f.couts_initiatives.get(t)} for t in types_initiatives],
        "defaut": f.defaut,
        "regles": {
            "marches": {k: {"nom": m["nom"], "segments": list(m["segments"]), "axes_carte": list(m["axes_carte"]),
                            "attributs": {a: {"nom": d["nom"], "plage": list(d["plage"]), "unite": d.get("unite")} for a, d in m["attributs"].items()}}
                        for k, m in monde["marches"].items()},
            "categories_media": list(monde["categories_media"]),
            "part_recherche_max": registre.valeur("m03.part_recherche_max"),
            "max_initiatives": registre.valeur("partie.max_initiatives"),
            "max_dimensions_objectif": registre.valeur("partie.max_dimensions_objectif_perceptuel"),
            "max_projets_actifs": registre.valeur("m06.max_projets_actifs"),
            "max_estimations": registre.valeur("m06.max_estimations"),
            "cout_faisabilite": registre.valeur("m06.cout_faisabilite"),
        },
    })


# ----------------------------------------------------------------------------------------
# Processus de calcul
# ----------------------------------------------------------------------------------------
_PARTIES: dict[int, PartieMoteur] = {}


def _partie(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]]) -> PartieMoteur:
    """Partie en mémoire à jour de l'historique (périodes 1..n), reconstruite si besoin."""
    p = _PARTIES.get(cle)
    n = len(historique)
    if p is not None and p.cfg == dict(cfg) and p.t >= n and all(
            p.suivi.etats[h["periode"]].empreinte() == h["empreinte"] for h in historique):
        if p.t > n:  # période simulée puis rouverte : on revient en arrière
            del p.suivi.etats[n + 1:]
            for k in list(p.console):
                if k > n:
                    del p.console[k]
            for k in list(p.journal):
                if k > n:
                    del p.journal[k]
            _reconstruire_vues(p)
        return p
    p = PartieMoteur(cfg)
    for h in historique:
        p.rejouer(h)
    _PARTIES[cle] = p
    return p


def _reconstruire_vues(p: PartieMoteur) -> None:
    etats = list(p.suivi.etats)
    p.suivi = SuiviVues(p.scenario, p.registre, p.graines, p.console)
    for e in etats:
        p.suivi.ajouter(e)


def w_initialiser(cle: int, cfg: Mapping[str, Any]) -> dict[str, Any]:
    _PARTIES.pop(cle, None)
    p = _partie(cle, cfg, [])
    sorties, _ = p.sorties(0)
    return {"empreinte": p.empreintes()[0], "sorties": sorties, "formulaires": p.formulaires(), "humains": p.humains(),
            "noms": p.noms(), "console": {}}


def w_verifier(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]], entreprise: str,
               decisions: Mapping[str, Any], console_t: Sequence[Any]) -> dict[str, Any]:
    p = _partie(cle, cfg, historique)
    try:
        return p.verifier(entreprise, decisions, console_t)
    except ErreurDecision as exc:
        return {"ok": False, "erreur": {"chemin": exc.chemin, "message": exc.message, "details": {}}, "validation": None}


def w_simuler(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]], humaines: Mapping[str, Any],
              journal_humains: Mapping[str, Any], console_t: Sequence[Any]) -> dict[str, Any]:
    """Clôture de la période suivante : décisions des bots, simulation, sorties, formulaires de la période d'après."""
    p = _partie(cle, cfg, historique)
    t = p.t + 1
    r = p.simuler(humaines, journal_humains, console_t)
    sorties, exactes = p.sorties(t)
    r.update({"periode": t, "empreinte": p.empreintes()[t], "sorties": sorties,
              "formulaires": p.formulaires() if t < int(cfg["nb_periodes"]) else {}})
    r["console"] = {**r.pop("console_bots"), "decomposition": exactes,
                    "validations": {f: validation_json(v) for f, v in p.suivi.etats[t].validations.items()}}
    if t == int(cfg["nb_periodes"]):
        r["console"]["indice_final"] = en_canonique(indice_final(p.registre, p.scenario, p.suivi.etats))
    return r


def w_oublier(cle: int | None = None) -> None:
    """Oublie une partie (ou toutes : restauration d'une sauvegarde)."""
    if cle is None:
        _PARTIES.clear()
    else:
        _PARTIES.pop(cle, None)


# -- console de l'enseignant ------------------------------------------------------------------
def w_catalogue(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    p = _partie(cle, cfg, historique)
    return console_moteur.catalogue(p.registre, p.scenario.ids_entreprises())


def w_actions(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]], actions: Sequence[Any]) -> list[dict[str, Any]]:
    """Contrôle des actions de console de la période suivant l'historique."""
    p = _partie(cle, cfg, historique)
    return console_moteur.controler_actions(p.registre, p.scenario.ids_entreprises(), len(historique) + 1, actions)


def w_interne(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]], t: int) -> dict[str, Any]:
    p = _partie(cle, cfg, historique)
    return console_moteur.variables_internes(p.suivi.etats[: len(historique) + 1], p.scenario, p.registre, t)


def w_classeur(cle: int, cfg: Mapping[str, Any], historique: Sequence[Mapping[str, Any]]) -> bytes:
    p = _partie(cle, cfg, historique)
    return console_moteur.classeur_partie(p.suivi.etats[: len(historique) + 1], p.scenario, p.registre)


def config_session(ligne: Mapping[str, Any]) -> dict[str, Any]:
    import json

    return {"scenario": ligne["scenario"], "registre": ligne["registre"], "graine": ligne["graine"],
            "nb_periodes": ligne["nb_periodes"], "places": {f: v for f, v in json.loads(ligne["places"]).items() if v != "humain"}}


__all__ = ["PartieMoteur", "config_session", "dataclasses", "w_actions", "w_catalogue", "w_classeur", "w_initialiser", "w_interne",
           "w_oublier", "w_simuler", "w_verifier"]
