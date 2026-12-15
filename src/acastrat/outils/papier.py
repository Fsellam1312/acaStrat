"""Partie « papier » du jalon PP1 : équipes humaines sur classeurs Excel, entreprises virtuelles, tour par tour (D29).

    acastrat papier preparer --scenario S.yaml --periodes 8 --graine 7 --bots F2=volume:normal,F4=defenseur:normal --partie DOSSIER
    acastrat papier tour --partie DOSSIER

Dossier de la partie :
- `partie.yaml` (paramètres, période courante, empreintes), `scenario.yaml` et `registre.yaml` (copies figées) ;
- `periode-<t>/<F>.xlsx` : classeur de décisions de l'équipe F pour la période t, prérempli (reconduction).
  On le distribue, on remet à sa place le fichier rendu par l'équipe, sous le même nom ;
- `periode-<t>/console.yaml` (facultatif) : actions de l'enseignant pour la période (prêts, événements) ;
- `periode-<t>/<F>.yaml` et `journal.yaml` : décisions relues, écrites par `papier tour` (trace d'audit) ;
- `rapports/<F>/rapport-periode-<tt>.xlsx` et `rapport.md` : rapports à remettre à l'équipe ;
- `resultats/` : sorties complètes de la partie (vue console, manifeste rejouable par `acastrat rejouer`).

`papier tour` relit tous les classeurs de la période, les contrôle comme le bouton « Vérifier » du formulaire et
ne simule rien si l'un d'eux est refusé (chaque erreur indique la feuille et la cellule). Sinon, il rejoue la partie
depuis la période 0 (le moteur est déterministe : les périodes passées sont reproduites à l'identique, ce que
vérifient les empreintes), simule la période, écrit les rapports et les classeurs de la période suivante.
"""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from .. import __version__
from ..engine.erreurs import ErreurDecision, ErreurMoteur
from ..engine.graines import Graines
from ..engine.tournoi import controler_decisions
from .classeur_decisions import (
    ErreurClasseur,
    ecrire_classeur_decisions,
    formulaire,
    lire_classeur_decisions,
)
from .rapport_excel import ecrire_rapport_equipe
from .tournoi import lire_places

FORMAT_PARTIE = 1
MOTIFS = {"variation": "variation maximale par période", "anti_dumping": "prix minimal", "controle_prix": "contrôle des prix"}


def _ecrire_yaml(chemin: Path, contenu: Any) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(yaml.safe_dump(contenu, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")


def lire_partie(dossier: Path) -> dict[str, Any]:
    chemin = dossier / "partie.yaml"
    if not chemin.is_file():
        raise ErreurMoteur(f"{dossier} : partie introuvable (lancez d'abord « acastrat papier preparer »)")
    cfg = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    if cfg.get("format") != FORMAT_PARTIE:
        raise ErreurMoteur(f"{chemin} : format de partie non pris en charge ({cfg.get('format')!r})")
    return cfg


def _simuler(dossier: Path, cfg: Mapping[str, Any], jusqua: int) -> tuple[Any, Any, dict[int, dict[str, Any]], dict[int, Any]]:
    from .cli import executer_avec_bots, lire_decisions

    decisions, console, journal = lire_decisions(dossier, jusqua)
    places = lire_places(cfg.get("bots"))
    partie, resultat, journal = executer_avec_bots(
        (dossier / "registre.yaml").read_text(encoding="utf-8"), (dossier / "scenario.yaml").read_text(encoding="utf-8"),
        int(cfg["graine"]), jusqua, decisions, console, journal, places)
    return partie, resultat, journal, console


def humains(partie: Any, cfg: Mapping[str, Any]) -> list[str]:
    places = lire_places(cfg.get("bots"))
    return [f for f in partie.scenario.ids_entreprises() if f not in places]


def _nom(partie: Any, f: str) -> str:
    return next((getattr(e, "nom", f) for e in partie.scenario.entreprises if e.id == f), f)


def _publier(dossier: Path, cfg: dict[str, Any], partie: Any, resultat: Any, journal: Mapping[int, Any], console: Mapping[int, Any]) -> None:
    """Sorties de la partie jusqu'à la période courante, rapports des équipes et classeurs de la période suivante."""
    from .cli import FORMAT_MANIFESTE, ecrire_bots, ecrire_sorties

    t = len(partie.etats) - 1
    sortie = dossier / "resultats"
    if sortie.exists():
        shutil.rmtree(sortie)
    scenario_texte = (dossier / "scenario.yaml").read_text(encoding="utf-8")
    soumises = {p: d for p, d in resultat.soumises.items() if d}
    manifeste = {
        "format": FORMAT_MANIFESTE, "moteur": __version__, "graine": int(cfg["graine"]), "periodes": t,
        "registre": (dossier / "registre.yaml").read_text(encoding="utf-8"), "scenario": scenario_texte,
        "decisions": {str(p): d for p, d in sorted(soumises.items())},
        "console": {str(p): a for p, a in sorted(console.items())},
        "journal": {str(p): j for p, j in sorted(journal.items())},
        "empreintes": {str(e.periode): e.empreinte() for e in partie.etats},
        "bots": {f: getattr(p, "libelle", p or "humain") for f, p in sorted(resultat.places.items())},
    }
    identifiant = str((yaml.safe_load(scenario_texte).get("scenario") or {}).get("identifiant", "?"))
    resumes = ecrire_sorties(sortie, partie, manifeste, identifiant, int(cfg["graine"]), journal)
    ecrire_bots(sortie, resultat)
    for f in humains(partie, cfg):
        rep = dossier / "rapports" / f
        ecrire_rapport_equipe(rep / f"rapport-periode-{t:02d}.xlsx", f, resumes[f], _nom(partie, f))
        shutil.copyfile(sortie / "equipes" / f / "rapport.md", rep / "rapport.md")
        if t < int(cfg["periodes"]):
            ecrire_classeur_decisions(dossier / f"periode-{t + 1}" / f"{f}.xlsx", formulaire(partie.etats[t], f, partie.registre, partie.scenario),
                                      partie.registre)
    cfg["periode_courante"] = t
    cfg["empreintes"] = {e.periode: e.empreinte() for e in partie.etats}
    _ecrire_yaml(dossier / "partie.yaml", cfg)


def preparer(dossier: Path, scenario_texte: str, registre_texte: str, graine: int, periodes: int, bots: str | None) -> list[str]:
    """Crée la partie, écrit les rapports de la période 0 et les classeurs de la période 1 ; renvoie les équipes humaines."""
    if (dossier / "partie.yaml").exists():
        raise ErreurMoteur(f"{dossier} contient déjà une partie : choisissez un autre dossier")
    try:
        lire_places(bots)
    except ValueError as exc:
        raise ErreurMoteur(f"--bots : {exc}") from exc
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "scenario.yaml").write_text(scenario_texte, encoding="utf-8")
    (dossier / "registre.yaml").write_text(registre_texte, encoding="utf-8")
    cfg: dict[str, Any] = {"format": FORMAT_PARTIE, "moteur": __version__, "graine": graine, "periodes": periodes, "bots": bots or "",
                           "periode_courante": 0, "empreintes": {}}
    try:
        partie, resultat, journal, console = _simuler(dossier, cfg, 0)
    except ErreurMoteur:
        shutil.rmtree(dossier)
        raise
    equipes = humains(partie, cfg)
    if not equipes:
        shutil.rmtree(dossier)
        raise ErreurMoteur("aucune équipe humaine : toutes les entreprises sont des bots")
    _publier(dossier, cfg, partie, resultat, journal, console)
    return equipes


def controler_classeurs(dossier: Path, cfg: Mapping[str, Any], precedent: Any, partie: Any, console: Any) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Relit et contrôle les classeurs de la période : (décisions, journal, erreurs)."""
    t = precedent.periode + 1
    decisions: dict[str, Any] = {}
    journal: dict[str, Any] = {}
    erreurs: list[str] = []
    for f in humains(partie, cfg):
        chemin = dossier / f"periode-{t}" / f"{f}.xlsx"
        if not chemin.is_file():
            erreurs.append(f"{f} : classeur {chemin} absent")
            continue
        try:
            lecture = lire_classeur_decisions(chemin, partie.registre)
        except ErreurClasseur as exc:
            erreurs += [f"{f} : {m}" for m in exc.messages]
            continue
        if (lecture.entreprise, lecture.periode) != (f, t):
            erreurs.append(f"{f} : {chemin.name} est le classeur de {lecture.entreprise} pour la période {lecture.periode}, "
                           f"pas celui de {f} pour la période {t}")
            continue
        if lecture.empreinte != precedent.empreinte():
            erreurs.append(f"{f} : {chemin.name} a été produit pour une autre partie ou un autre état de la période {t - 1}")
            continue
        erreur, _ = controler_decisions(precedent, f, lecture.decisions, partie.scenario, partie.registre, Graines(int(cfg["graine"])),
                                        console.get(t, ()))
        if erreur is not None:
            erreurs.append(f"{f} : {chemin.name} — {lecture.localiser(erreur)}")
            continue
        decisions[f] = lecture.decisions
        if lecture.journal:
            journal[f] = lecture.journal
    return decisions, journal, erreurs


def tour(dossier: Path) -> tuple[int, list[str], list[str]]:
    """Joue la période suivante : (période jouée, équipes humaines, remarques). Lève `ErreurClasseur` si un classeur est refusé."""
    cfg = lire_partie(dossier)
    t = int(cfg["periode_courante"]) + 1
    if t > int(cfg["periodes"]):
        raise ErreurMoteur(f"la partie est terminée ({cfg['periodes']} périodes jouées)")
    partie, _, _, console = _simuler(dossier, cfg, t - 1)
    attendues = {int(p): e for p, e in (cfg.get("empreintes") or {}).items()}
    if partie.etats[-1].empreinte() != attendues.get(t - 1):
        raise ErreurMoteur(f"l'état de la période {t - 1} ne correspond plus à celui de la partie : un fichier d'une période "
                           "passée (décisions, console) ou le scénario a été modifié")
    console = {**console, **_lire_console(dossier, t)}
    decisions, journal, erreurs = controler_classeurs(dossier, cfg, partie.etats[-1], partie, console)
    if erreurs:
        raise ErreurClasseur(erreurs)
    for f, d in decisions.items():
        _ecrire_yaml(dossier / f"periode-{t}" / f"{f}.yaml", d)
    if journal:
        _ecrire_yaml(dossier / f"periode-{t}" / "journal.yaml", journal)
    try:
        partie, resultat, journal_complet, console = _simuler(dossier, cfg, t)
    except ErreurDecision as exc:  # contrôle conjoint (deux équipes lancent le même nom de marque…)
        for f in decisions:
            (dossier / f"periode-{t}" / f"{f}.yaml").unlink(missing_ok=True)
        (dossier / f"periode-{t}" / "journal.yaml").unlink(missing_ok=True)
        raise ErreurClasseur([f"contrôle de la période {t} : {exc}"]) from exc
    _publier(dossier, cfg, partie, resultat, journal_complet, console)
    remarques = []
    for f in humains(partie, cfg):
        v = partie.etats[t].validations[f]
        for e in v.ecretages:
            remarques.append(f"{f} : prix de {e['marque']} ramené de {_euros(e['demande'])} à {_euros(e['applique'])} "
                             f"({MOTIFS.get(e['motif'], e['motif'])})")
        if v.coupes:
            remarques.append(f"{f} : budget dépassé, {len(v.coupes)} dépense(s) coupée(s) (voir le rapport)")
    for r in resultat.rejets:
        if r["periode"] == t:
            remarques.append(f"bot {r['entreprise']} : jeu rejeté, reconduction ({r['message']})")
    return t, humains(partie, cfg), remarques


def _euros(x: float) -> str:
    return f"{x:,.2f} €".replace(",", " ").replace(".", ",")


def _lire_console(dossier: Path, t: int) -> dict[int, list[Any]]:
    chemin = dossier / f"periode-{t}" / "console.yaml"
    if not chemin.is_file():
        return {}
    contenu = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    if not isinstance(contenu, list):
        raise ErreurMoteur(f"{chemin} : une liste d'actions est attendue")
    return {t: contenu}
