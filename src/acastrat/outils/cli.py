"""Ligne de commande du moteur.

    acastrat simuler --scenario S.yaml --periodes N --graine G [--decisions DOSSIER] [--bots F2=volume:normal,…] --sortie DOSSIER
    acastrat rejouer --manifeste DOSSIER/manifeste.json
    acastrat tournoi --scenario S.yaml --parties 100 --periodes 8 [--composition rotation|niveaux|fixe] --sortie DOSSIER
    acastrat papier preparer --scenario S.yaml --periodes 8 --graine G [--bots F2=volume:normal,…] --partie DOSSIER
    acastrat papier tour --partie DOSSIER
    acastrat serveur [--port 8000] [--donnees DOSSIER]

`papier` : partie sur classeurs Excel (jalon PP1), voir `outils/papier.py`.

Entreprises virtuelles (`--bots`) : `F2=volume:normal` (archétype : defenseur, prospecteur, suiveur, volume,
specialiste, reactif ; niveau : facile, normal, expert), `F3=reconduction` ou `F4=aleatoire`. Un bot décide à
partir de sa seule vue d'équipe ; ses décisions sont enregistrées dans le manifeste (le rejeu n'appelle pas les
bots) et son raisonnement dans `console/bots/<F>.md`.

Dossier de décisions : `DOSSIER/periode-<t>/<entreprise>.yaml` (par exemple `periode-1/F2.yaml`).
Une entreprise sans fichier reçoit le jeu par défaut (reconduction). Les actions de l'enseignant
d'une période (prêts…) sont dans `DOSSIER/periode-<t>/console.yaml` (liste), par exemple :
`- {type: pret, entreprise: F2, montant: 5000000, taux: 0.08, duree: 3}`.
Les événements M10 annoncés par l'enseignant s'y ajoutent, par exemple :
`- {type: evenement, code: EV-REG, marche: dialoq, attribut: securite, seuil: 6, periode_effet: 4}`.
Le journal des équipes (prévisions de la période, M11 §4.5) est dans `DOSSIER/periode-<t>/journal.yaml` :
`F1: {previsions: [{indicateur: ventes, marque: F1-D-01, valeur: 250000, intervalle: [200000, 300000]}]}`.

`simuler` écrit dans le dossier de sortie :
- `periode-<tt>.json` : état complet de chaque période (sérialisation canonique) ;
- `empreintes.txt` : empreinte SHA-256 de chaque état ;
- `rapport.md` : rapport lisible (budget, marché, canaux, capacité, R&D, comptes, indice) ;
- `rapports.xlsx` : classeur des rapports (indice, comptes de résultat, marques, prêts, coupes, grand livre) ;
- `equipes/<F>/periode-<tt>.json` et `equipes/<F>/rapport.md` : ce que reçoit chaque équipe (actualités, rapport
  d'entreprise, études livrées, décomposition causale en 4 barres, analyse des écarts, coach, journal) ;
- `console/decomposition.json` : décomposition exacte (et détail par levier avec `--leviers`) ;
- `manifeste.json` : toutes les entrées (registre, scénario, décisions, graine) et les empreintes.
`rejouer` recalcule la partie à partir du seul manifeste et compare les empreintes.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml

from .. import __version__
from ..engine import pipeline
from ..engine import scenario as module_scenario
from ..engine.canonique import json_canonique
from ..engine.erreurs import ErreurMoteur
from ..engine.etat import EtatPeriode
from ..engine.modules.m08_finance import indice_final
from ..engine.registre import Registre, chemin_registre_par_defaut
from ..engine.tournoi import jouer_partie
from .equipes import ecrire_sorties_equipes
from .excel import ecrire_classeur
from .tournoi import ecrire_tournoi, executer_tournoi, lire_places, rapport_tournoi

FORMAT_MANIFESTE = 1


# ----------------------------------------------------------------------------------------
# Entrées
# ----------------------------------------------------------------------------------------
def lire_decisions(
    dossier: Path | None, nb_periodes: int
) -> tuple[dict[int, dict[str, Any]], dict[int, list[Any]], dict[int, dict[str, Any]]]:
    """Décisions par période et par entreprise, actions de console et journal des équipes par période."""
    decisions: dict[int, dict[str, Any]] = {}
    console: dict[int, list[Any]] = {}
    journal: dict[int, dict[str, Any]] = {}
    if dossier is None:
        return decisions, console, journal
    if not dossier.is_dir():
        raise ErreurMoteur(f"dossier de décisions introuvable : {dossier}")
    for t in range(1, nb_periodes + 1):
        sous = dossier / f"periode-{t}"
        if not sous.is_dir():
            continue
        for fichier in sorted(sous.glob("*.yaml")):
            contenu = yaml.safe_load(fichier.read_text(encoding="utf-8"))
            if fichier.stem == "console":
                if not isinstance(contenu, list):
                    raise ErreurMoteur(f"{fichier} : une liste d'actions est attendue")
                console[t] = contenu
            elif fichier.stem == "journal":
                if not isinstance(contenu, dict):
                    raise ErreurMoteur(f"{fichier} : un dictionnaire entreprise -> journal est attendu")
                journal[t] = contenu
            else:
                decisions.setdefault(t, {})[fichier.stem] = contenu if contenu is not None else {}
    return decisions, console, journal


@dataclasses.dataclass(frozen=True)
class Partie:
    scenario: Any
    registre: Registre
    etats: list[EtatPeriode]
    graine: int = 0
    console: Mapping[int, Sequence[Any]] | None = None


def executer(
    registre_texte: str,
    scenario_texte: str,
    graine: int,
    nb_periodes: int,
    decisions: Mapping[int, Mapping[str, Any]],
    console: Mapping[int, Sequence[Any]] | None = None,
) -> Partie:
    scenario, registre = charger_partie(registre_texte, scenario_texte)
    etats = pipeline.simuler_partie(scenario, registre, graine, nb_periodes, decisions, console)
    return Partie(scenario, registre, etats, graine, dict(console or {}))


# ----------------------------------------------------------------------------------------
# Sorties
# ----------------------------------------------------------------------------------------
def euros(centimes: int) -> str:
    signe = "−" if centimes < 0 else ""
    e = round(abs(centimes) / 100)
    return f"{signe}{e:,}".replace(",", " ") + " €"


def rapport(etats: Sequence[EtatPeriode], scenario_id: str, graine: int, final: Mapping[str, Mapping[str, Any]] | None = None) -> str:
    lignes = [
        f"# Rapport de simulation — {scenario_id}",
        "",
        f"Moteur acaStrat {__version__} · graine {graine} · {len(etats) - 1} période(s).",
        "",
        "Modules actifs : contrôle des décisions et budget, environnement, demande de catégorie, perceptions",
        "(apprentissage, publicité, axes de la carte), communication (notoriété, activation), distribution",
        "(couverture des canaux, force commerciale), choix des clients, capacité (plan, effet d'expérience, parc GPU",
        "et cloud, coûts de service), R&D et portefeuille (projets, achèvement, lancer, modifier, retirer),",
        "comptes de résultat, prêts et indice, études de marché, rapports d'équipe, décomposition causale et coach",
        "(sorties par équipe dans `equipes/`). Les bots arrivent avec l'incrément suivant.",
        "",
    ]
    for etat in etats[1:]:
        fin = etat.sous_etat("finance")
        env = etat.sous_etat("env")
        lignes += [
            f"## Période {etat.periode}",
            "",
            f"Indice des prix : {env.ipc:.4f} (période suivante : {env.ipc_suivant:.4f}). Empreinte : `{etat.empreinte()[:16]}`.",
            "",
            "| Entreprise | Décisions | Budget | Engagements demandés | Engagements retenus | Coupes | Écrêtages | Contribution nette | Budget t+1 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for f, v in sorted(etat.validations.items()):
            lignes.append(
                f"| {f} | {'par défaut' if v.decisions_par_defaut else 'soumises'} | {euros(v.budget)} | "
                f"{euros(v.engagements_avant)} | {euros(v.engagements_apres)} | {len(v.coupes)} | {len(v.ecretages)} | "
                f"{euros(fin.contribution_nette[f])} | {euros(fin.budget_suivant[f])} |"
            )
        lignes += _tableau_marche(etat)
        lignes += _tableau_canaux(etat)
        lignes += _tableau_capacite(etat)
        lignes += _tableau_rd(etat)
        lignes += _tableau_comptes(etat)
        lignes += _tableau_indice(etat)
        depassements = [(f, v.depassement_force_commerciale) for f, v in sorted(etat.validations.items()) if v.depassement_force_commerciale]
        if depassements:
            lignes += ["", "Dépassements dus à la force commerciale (jamais coupée) : " + ", ".join(f"{f} {euros(d)}" for f, d in depassements) + "."]
        lignes.append("")
    if final:
        lignes += [
            f"## Indice final (période {etats[-1].periode})", "",
            "Règle de fin de partie : dans la contribution du dernier tour, les dépenses de publicité, de force commerciale",
            "et de R&D sont remplacées par leur moyenne sur les périodes précédentes.", "",
            "| Entreprise | Indice final | Ajustement de la contribution |", "|---|---:|---:|",
        ]
        for f, v in sorted(final.items()):
            lignes.append(f"| {f} | {v['indice']:.0f} | {euros(v['ajustement_contribution'])} |")
        lignes.append("")
    return "\n".join(lignes)


def _sieges(x: float) -> str:
    return f"{round(x):,}".replace(",", "\u202f")


def _tableau_marche(etat: EtatPeriode) -> list[str]:
    marche = etat.sous_etat("marche")
    if not marche.ventes:
        return []
    portefeuille = etat.sous_etat("portefeuille")
    comptes = etat.sous_etat("finance").comptes
    total = {b: sum(sum(c.values()) for c in segs.values()) for b, segs in marche.ventes.items()}
    notoriete = etat.sous_etat("communication").notoriete
    population = etat.sous_etat("demande").population
    lignes = ["", "| Marque | Entreprise | Prix | Notoriété | Ventes (sièges) | Part en volume | Chiffre d'affaires | Ventes perdues |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for m in sorted(portefeuille.actives(), key=lambda m: m.id):
        par_marche = sum(v for b, v in total.items() if any(x.id == b and x.marche == m.marche for x in portefeuille.marques))
        prix = etat.decisions_appliquees[m.entreprise].formulaires["mix"][m.id]["prix"]
        ca = comptes[m.entreprise].par_marque[m.id]["chiffre_affaires"] if m.entreprise in comptes else 0
        part = f"{100 * total.get(m.id, 0.0) / par_marche if par_marche else 0:.1f}".replace(".", ",")
        a = notoriete.get(m.id, {})
        poids = sum(population[s] for s in a)
        moyenne = f"{100 * sum(population[s] * v for s, v in a.items()) / poids if poids else 0:.0f} %"
        lignes.append(
            f"| {m.id} {m.nom} | {m.entreprise} | {_sieges(prix)} € | {moyenne} | {_sieges(total.get(m.id, 0.0))} | "
            f"{part} % | {euros(ca)} | {_sieges(marche.ventes_perdues.get(m.id, 0.0))} |"
        )
    return lignes


NOMS_CANAUX = {"direct": "Direct", "app": "Magasins", "grands_comptes": "Grands comptes", "integrateurs": "Intégrateurs"}


def _tableau_canaux(etat: EtatPeriode) -> list[str]:
    """Ventes (sièges), couverture et prix net par canal : l'économie de chaque canal."""
    marche = etat.sous_etat("marche")
    if not marche.ventes:
        return []
    distribution = etat.sous_etat("distribution")
    canaux = list(NOMS_CANAUX)
    lignes = ["", "Ventes par canal — sièges (couverture ; prix net par siège)", "",
              "| Marque | " + " | ".join(NOMS_CANAUX[c] for c in canaux) + " |",
              "|---|" + "---:|" * len(canaux)]
    for m in sorted(etat.sous_etat("portefeuille").actives(), key=lambda m: m.id):
        cellules = []
        for c in canaux:
            q = sum(v.get(c, 0.0) for v in marche.ventes.get(m.id, {}).values())
            cov = distribution.couverture.get(m.id, {}).get(c, 0.0)
            pn = distribution.prix_nets.get(m.id, {}).get(c, 0.0)
            cellules.append(f"{_sieges(q)} ({100 * cov:.0f} % ; {_sieges(pn)} €)")
        lignes.append(f"| {m.id} {m.nom} | " + " | ".join(cellules) + " |")
    return lignes


def _tableau_capacite(etat: EtatPeriode) -> list[str]:
    """Plan, sièges servis et perdus, intensité de calcul, coût de service par siège et utilisation du parc."""
    cap = etat.sous_etat("capacite")
    if not cap.sieges_servis:
        return []
    marche = etat.sous_etat("marche")
    lignes = ["", "| Marque | Plan (sièges) | Servis | Perdus | Intensité (UC/siège) | Coût de service par siège | Coût estimé t+1 |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for m in sorted(etat.sous_etat("portefeuille").actives(), key=lambda m: m.id):
        plan = etat.decisions_appliquees[m.entreprise].formulaires["mix"][m.id]["plan_capacite"]
        lignes.append(
            f"| {m.id} {m.nom} | {_sieges(plan)} | {_sieges(cap.sieges_servis.get(m.id, 0.0))} | "
            f"{_sieges(marche.ventes_perdues.get(m.id, 0.0))} | {cap.intensite.get(m.id, 0.0):.1f} | "
            f"{cap.cout_unitaire.get(m.id, 0.0):.2f} € | {cap.cout_unitaire_estime.get(m.id, 0.0):.2f} € |".replace(".", ",")
        )
    utilisation = ", ".join(f"{f} {100 * u:.0f} %" for f, u in sorted(cap.utilisation_parc.items()))
    if utilisation:
        lignes += ["", f"Utilisation du parc GPU : {utilisation}."]
    return lignes


def _tableau_comptes(etat: EtatPeriode) -> list[str]:
    """Compte de résultat de la division (M08 §4.2)."""
    comptes = etat.sous_etat("finance").comptes
    lignes = ["", "| Entreprise | Chiffre d'affaires | Contribution après marketing | R&D | Études | Recrutements | Capacité inutilisée | Intérêts | Exceptionnels | Contribution nette |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for f, cr in sorted(comptes.items()):
        d = cr.division
        lignes.append(
            f"| {f} | {euros(d['chiffre_affaires'])} | {euros(d['contribution_apres_marketing'])} | {euros(d['rd'])} | "
            f"{euros(d['etudes'])} | {euros(d['recrutement_licenciement'])} | {euros(d['capacite_inutilisee'])} | "
            f"{euros(d['interets'])} | {euros(d['exceptionnels'])} | {euros(d['contribution_nette'])} |"
        )
    return lignes


def _tableau_indice(etat: EtatPeriode) -> list[str]:
    """Indice publié et ses composantes bornées (M08 §4.6)."""
    fin = etat.sous_etat("finance")
    if not fin.indice:
        return []
    lignes = ["", "| Entreprise | Indice | R1 Contribution | R2 Part en valeur | R3 Croissance | R4 Renouvellement |",
              "|---|---:|---:|---:|---:|---:|"]
    for f in sorted(fin.indice):
        r = fin.composantes_indice[f]
        valeurs = " | ".join(f"{r[c]:.2f}".replace(".", ",") for c in ("contribution", "part_valeur", "croissance", "renouvellement"))
        lignes.append(f"| {f} | {fin.indice[f]:.0f} | {valeurs} |")
    return lignes


STATUTS_PROJET = {"en_cours": "en cours", "acheve": "achevé", "abandonne": "abandonné"}


def _tableau_rd(etat: EtatPeriode) -> list[str]:
    """Opérations de portefeuille de la période et projets R&D créés depuis la période 0."""
    pf = etat.sous_etat("portefeuille")
    lignes = []
    evenements = []
    for m in pf.marques:
        if m.periode_lancement == etat.periode:
            evenements.append(f"lancement de {m.id} {m.nom} ({m.projet})")
        if m.periode_modification == etat.periode:
            evenements.append(f"modification de {m.id} {m.nom} ({m.projet})")
        if m.periode_retrait == etat.periode:
            evenements.append(f"retrait de {m.id} {m.nom} (coût {euros(pf.couts_retrait.get(m.id, 0))})")
    if evenements:
        lignes += ["", "Portefeuille : " + " ; ".join(evenements) + "."]
    projets = [p for p in pf.projets if p.periode_creation > 0]
    if not projets:
        return lignes
    lignes += ["", "| Projet | Nom | Statut | Dépense cumulée | Budget restant requis | Intensité de base (minimale) |",
               "|---|---|---|---:|---:|---:|"]
    for p in projets:
        restant = euros(max(0, p.budget_requis - p.depense)) if p.statut == "en_cours" else "—"
        intensite = f"{p.intensite_base:.1f} ({p.intensite_min:.1f})".replace(".", ",") if p.statut == "acheve" else "—"
        lignes.append(f"| {p.id} | {p.nom} | {STATUTS_PROJET[p.statut]} | {euros(p.depense)} | {restant} | {intensite} |")
    return lignes


def ecrire_sorties(sortie: Path, partie: Partie, manifeste: Mapping[str, Any], scenario_id: str, graine: int,
                   journal: Mapping[int, Mapping[str, Any]] | None = None, leviers: bool = False) -> dict[str, list[dict[str, Any]]]:
    """Écrit les sorties ; renvoie les sorties d'équipe de chaque période (par entreprise)."""
    etats = partie.etats
    sortie.mkdir(parents=True, exist_ok=True)
    for etat in etats:
        (sortie / f"periode-{etat.periode:02d}.json").write_text(json_canonique(etat) + "\n", encoding="utf-8")
    (sortie / "empreintes.txt").write_text("".join(f"{e.periode:02d} {e.empreinte()}\n" for e in etats), encoding="utf-8")
    final = indice_final(partie.registre, partie.scenario, etats) if len(etats) > 1 else {}
    (sortie / "rapport.md").write_text(rapport(etats, scenario_id, graine, final), encoding="utf-8")
    ecrire_classeur(sortie / "rapports.xlsx", etats, final)
    resumes = ecrire_sorties_equipes(sortie, partie, journal, leviers)
    (sortie / "manifeste.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return resumes


# ----------------------------------------------------------------------------------------
# Commandes
# ----------------------------------------------------------------------------------------
def executer_avec_bots(registre_texte: str, scenario_texte: str, graine: int, nb_periodes: int,
                      decisions: Mapping[int, Mapping[str, Any]], console: Mapping[int, Sequence[Any]],
                      journal: Mapping[int, Mapping[str, Any]], places: Mapping[str, Any]) -> tuple[Partie, Any, dict[int, dict[str, Any]]]:
    """Partie avec entreprises virtuelles : (partie, résultat, journal des équipes et des bots)."""
    scenario, registre = charger_partie(registre_texte, scenario_texte)
    inconnues = set(places) - set(scenario.ids_entreprises())
    if inconnues:
        raise ErreurMoteur(f"--bots : entreprise(s) inconnue(s) {sorted(inconnues)}")
    try:
        resultat = jouer_partie(scenario, registre, graine, nb_periodes, places, decisions, console)
    except ValueError as exc:
        raise ErreurMoteur(f"--bots : {exc}") from exc
    fusion: dict[int, dict[str, Any]] = {t: dict(j) for t, j in journal.items()}
    for t, j in resultat.journal.items():
        fusion.setdefault(t, {}).update(j)
    return Partie(scenario, registre, resultat.etats, graine, dict(console)), resultat, fusion


def charger_partie(registre_texte: str, scenario_texte: str) -> tuple[Any, Registre]:
    base = Registre.depuis_texte(registre_texte)
    try:
        brut = yaml.safe_load(scenario_texte)
    except yaml.YAMLError as exc:
        raise ErreurMoteur(f"scénario illisible : {exc}") from exc
    scenario = module_scenario.depuis_dict(brut, base)
    return scenario, scenario.registre(base)


def ecrire_bots(sortie: Path, resultat: Any) -> None:
    """Raisonnement, journal et erreurs de chaque bot (console seulement, M12 §4.6)."""
    dossier = sortie / "console" / "bots"
    dossier.mkdir(parents=True, exist_ok=True)
    for f, place in sorted(resultat.places.items()):
        if place is None:
            continue
        libelle = getattr(place, "libelle", str(place))
        lignes = [f"# Entreprise virtuelle {f} — {libelle}", ""]
        for t, decisions in sorted(resultat.decisions_bots.items()):
            d = decisions.get(f)
            if d is None:
                continue
            lignes += [f"## Décisions pour la période {t}", ""]
            lignes += [f"- {l}" for l in d.raisonnement]
            for r in resultat.rejets:
                if r["periode"] == t and r["entreprise"] == f:
                    lignes.append(f"- **Jeu rejeté** ({r['message']}) : reconduction appliquée.")
            for c in resultat.corrections:
                if c["periode"] == t and c["entreprise"] == f:
                    lignes.append(f"- Prix de {c['marque']} relevé à {c['prix']:.2f} € (prix minimal affiché par le formulaire).")
            lignes.append("")
        (dossier / f"{f}.md").write_text("\n".join(lignes), encoding="utf-8")


def commande_simuler(args: argparse.Namespace) -> int:
    registre_texte = Path(args.registre or chemin_registre_par_defaut()).read_text(encoding="utf-8")
    scenario_texte = Path(args.scenario).read_text(encoding="utf-8")
    decisions, console, journal = lire_decisions(Path(args.decisions) if args.decisions else None, args.periodes)
    places = lire_places(args.bots)
    resultat = None
    if places:
        partie, resultat, journal = executer_avec_bots(registre_texte, scenario_texte, args.graine, args.periodes,
                                                      decisions, console, journal, places)
        decisions = {t: d for t, d in resultat.soumises.items() if d}
    else:
        partie = executer(registre_texte, scenario_texte, args.graine, args.periodes, decisions, console)
    etats = partie.etats
    scenario_id = str((yaml.safe_load(scenario_texte).get("scenario") or {}).get("identifiant", "?"))
    manifeste = {
        "format": FORMAT_MANIFESTE,
        "moteur": __version__,
        "graine": args.graine,
        "periodes": args.periodes,
        "registre": registre_texte,
        "scenario": scenario_texte,
        "decisions": {str(t): d for t, d in sorted(decisions.items())},
        "console": {str(t): a for t, a in sorted(console.items())},
        "journal": {str(t): j for t, j in sorted(journal.items())},
        "empreintes": {str(e.periode): e.empreinte() for e in etats},
    }
    if places:
        manifeste["bots"] = {f: getattr(p, "libelle", p or "humain") for f, p in sorted(places.items())}
    ecrire_sorties(Path(args.sortie), partie, manifeste, scenario_id, args.graine, journal, args.leviers)
    if resultat is not None:
        ecrire_bots(Path(args.sortie), resultat)
        if resultat.rejets:
            print(f"attention : {len(resultat.rejets)} jeu(x) de décisions de bot rejeté(s), voir console/bots/", file=sys.stderr)
    print(f"{len(etats) - 1} période(s) simulée(s). Empreinte finale : {etats[-1].empreinte()}")
    print(f"Sorties : {args.sortie}")
    return 0


def commande_rejouer(args: argparse.Namespace) -> int:
    chemin = Path(args.manifeste)
    if chemin.is_dir():
        chemin = chemin / "manifeste.json"
    m = json.loads(chemin.read_text(encoding="utf-8"))
    if m.get("format") != FORMAT_MANIFESTE:
        raise ErreurMoteur(f"format de manifeste non pris en charge : {m.get('format')!r}")
    if m.get("moteur") != __version__:
        print(f"attention : manifeste produit par le moteur {m.get('moteur')}, rejoué avec {__version__}", file=sys.stderr)
    decisions = {int(t): d for t, d in m["decisions"].items()}
    console = {int(t): a for t, a in m.get("console", {}).items()}
    etats = executer(m["registre"], m["scenario"], m["graine"], m["periodes"], decisions, console).etats
    ecarts = [
        (e.periode, m["empreintes"].get(str(e.periode)), e.empreinte())
        for e in etats
        if m["empreintes"].get(str(e.periode)) != e.empreinte()
    ]
    if ecarts:
        for periode, attendue, obtenue in ecarts:
            print(f"période {periode} : empreinte attendue {attendue}, obtenue {obtenue}")
        print("Rejeu NON identique.")
        return 1
    print(f"Rejeu identique sur {len(etats)} état(s) (périodes 0 à {len(etats) - 1}).")
    return 0


def commande_tournoi(args: argparse.Namespace) -> int:
    registre_texte = Path(args.registre or chemin_registre_par_defaut()).read_text(encoding="utf-8")
    scenario_texte = Path(args.scenario).read_text(encoding="utf-8")
    places = lire_places(args.places)
    if args.composition == "fixe" and not places:
        raise ErreurMoteur("--composition fixe : indiquez les places avec --places F1=defenseur:normal,…")
    try:
        resultat = executer_tournoi(registre_texte, scenario_texte, args.parties, args.periodes, args.graine, args.composition,
                                    places, args.niveau, args.archetype, args.processus)
    except ValueError as exc:
        raise ErreurMoteur(str(exc)) from exc
    ecrire_tournoi(Path(args.sortie), resultat)
    print(rapport_tournoi(resultat))
    print(f"Sorties : {args.sortie}")
    return 0


def commande_papier_preparer(args: argparse.Namespace) -> int:
    from .papier import preparer

    registre_texte = Path(args.registre or chemin_registre_par_defaut()).read_text(encoding="utf-8")
    scenario_texte = Path(args.scenario).read_text(encoding="utf-8")
    dossier = Path(args.partie)
    equipes = preparer(dossier, scenario_texte, registre_texte, args.graine, args.periodes, args.bots)
    print(f"Partie créée dans {dossier} ({args.periodes} périodes, équipes humaines : {', '.join(equipes)}).")
    print(f"À distribuer : {dossier / 'periode-1'}/<équipe>.xlsx et {dossier / 'rapports'}/<équipe>/rapport-periode-00.xlsx")
    print("Remettez chaque classeur rendu à sa place, sous le même nom, puis lancez « acastrat papier tour ».")
    return 0


def commande_papier_tour(args: argparse.Namespace) -> int:
    from .classeur_decisions import ErreurClasseur
    from .papier import lire_partie, tour

    dossier = Path(args.partie)
    try:
        t, equipes, remarques = tour(dossier)
    except ErreurClasseur as exc:
        print("Période non simulée : corrigez les classeurs suivants puis relancez.", file=sys.stderr)
        for m in exc.messages:
            print(f"- {m}", file=sys.stderr)
        return 2
    cfg = lire_partie(dossier)
    print(f"Période {t} simulée. Empreinte : {cfg['empreintes'][t]}")
    for r in remarques:
        print(f"- {r}")
    print(f"Rapports : {dossier / 'rapports'}/<équipe>/rapport-periode-{t:02d}.xlsx")
    if t < int(cfg["periodes"]):
        print(f"Classeurs de la période {t + 1} : {dossier / f'periode-{t + 1}'}/<équipe>.xlsx ({', '.join(equipes)})")
    else:
        print(f"Partie terminée. Indice final et classement : {dossier / 'resultats' / 'rapport.md'}")
    return 0


def commande_serveur(args: argparse.Namespace) -> int:
    import uvicorn

    from ..app.serveur import Config, adresses_locales, creer_app

    donnees = Path(args.donnees)
    config = Config(base=donnees / "acastrat.sqlite", scenarios=Path(args.scenarios),
                    registre=Path(args.registre) if args.registre else None)
    print(f"acaStrat {__version__} — serveur de partie")
    print(f"Console de l'enseignant (sur ce poste seulement) : http://127.0.0.1:{args.port}/console")
    for a in adresses_locales():
        print(f"Adresse à donner aux équipes : http://{a}:{args.port}/")
    uvicorn.run(creer_app(config), host=args.hote, port=args.port, log_level="warning")
    return 0


def construire_analyseur() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="acastrat", description="Moteur de simulation acaStrat")
    p.add_argument("--version", action="version", version=f"acaStrat {__version__}")
    sous = p.add_subparsers(dest="commande", required=True)

    s = sous.add_parser("simuler", help="simule une partie à partir d'un scénario")
    s.add_argument("--scenario", required=True)
    s.add_argument("--registre", help="registre des paramètres (par défaut : docs/07-registre-parametres.yaml)")
    s.add_argument("--periodes", type=int, required=True)
    s.add_argument("--graine", type=int, required=True)
    s.add_argument("--decisions", help="dossier des décisions (periode-<t>/<entreprise>.yaml)")
    s.add_argument("--sortie", required=True)
    s.add_argument("--leviers", action="store_true",
                   help="calcule aussi le détail de la décomposition par levier (console ; environ 6 s par équipe et par période)")
    s.add_argument("--bots", help="entreprises virtuelles, par exemple F2=volume:normal,F3=defenseur:expert")
    s.set_defaults(fonction=commande_simuler)

    r = sous.add_parser("rejouer", help="rejoue une partie depuis son manifeste et compare les empreintes")
    r.add_argument("--manifeste", required=True)
    r.set_defaults(fonction=commande_rejouer)

    o = sous.add_parser("tournoi", help="tournoi de bots : parties en parallèle et mesures agrégées")
    o.add_argument("--scenario", required=True)
    o.add_argument("--registre", help="registre des paramètres (par défaut : docs/07-registre-parametres.yaml)")
    o.add_argument("--parties", type=int, default=100)
    o.add_argument("--periodes", type=int, default=8)
    o.add_argument("--graine", type=int, default=1, help="graine de la première partie (les suivantes : +1)")
    o.add_argument("--composition", choices=("rotation", "niveaux", "fixe"), default="rotation")
    o.add_argument("--niveau", choices=("facile", "normal", "expert"), default="normal", help="niveau des bots (rotation)")
    o.add_argument("--archetype", default="defenseur", help="archétype commun (composition niveaux)")
    o.add_argument("--places", help="places de la composition fixe, par exemple F1=defenseur:normal,F2=aleatoire")
    o.add_argument("--processus", type=int, default=None, help="processus parallèles (par défaut : nombre de cœurs)")
    o.add_argument("--sortie", required=True)
    o.set_defaults(fonction=commande_tournoi)

    pa = sous.add_parser("papier", help="partie sur classeurs Excel (équipes humaines et bots), tour par tour")
    ps = pa.add_subparsers(dest="action", required=True)
    pp = ps.add_parser("preparer", help="crée la partie, les rapports de la période 0 et les classeurs de la période 1")
    pp.add_argument("--scenario", required=True)
    pp.add_argument("--registre", help="registre des paramètres (par défaut : docs/07-registre-parametres.yaml)")
    pp.add_argument("--periodes", type=int, required=True)
    pp.add_argument("--graine", type=int, required=True)
    pp.add_argument("--bots", help="entreprises virtuelles, par exemple F2=volume:normal ; les autres sont des équipes humaines")
    pp.add_argument("--partie", required=True, help="dossier de la partie (créé)")
    pp.set_defaults(fonction=commande_papier_preparer)
    pt = ps.add_parser("tour", help="relit les classeurs de la période, simule, écrit les rapports et les classeurs suivants")
    pt.add_argument("--partie", required=True)
    pt.set_defaults(fonction=commande_papier_tour)

    sv = sous.add_parser("serveur", help="serveur de partie en réseau local (interface des équipes et console)")
    sv.add_argument("--port", type=int, default=8000)
    sv.add_argument("--hote", default="0.0.0.0", help="interface d'écoute (0.0.0.0 : tout le réseau local)")
    sv.add_argument("--donnees", default="donnees", help="dossier de la base de données")
    sv.add_argument("--scenarios", default="scenarios", help="dossier des scénarios proposés à la console")
    sv.add_argument("--registre", help="registre des paramètres (par défaut : docs/07-registre-parametres.yaml)")
    sv.set_defaults(fonction=commande_serveur)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = construire_analyseur().parse_args(argv)
    if getattr(args, "periodes", 1) < 1:
        print("erreur : --periodes doit être ≥ 1", file=sys.stderr)
        return 2
    try:
        return args.fonction(args)
    except ErreurMoteur as exc:
        print(f"erreur : {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
