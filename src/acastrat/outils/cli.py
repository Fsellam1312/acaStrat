"""Ligne de commande du moteur.

    acastrat simuler --scenario S.yaml --periodes N --graine G [--decisions DOSSIER] --sortie DOSSIER
    acastrat rejouer --manifeste DOSSIER/manifeste.json

Dossier de décisions : `DOSSIER/periode-<t>/<entreprise>.yaml` (par exemple `periode-1/F2.yaml`).
Une entreprise sans fichier reçoit le jeu par défaut (reconduction).

`simuler` écrit dans le dossier de sortie :
- `periode-<tt>.json` : état complet de chaque période (sérialisation canonique) ;
- `empreintes.txt` : empreinte SHA-256 de chaque état ;
- `rapport.md` : synthèse budgétaire lisible ;
- `manifeste.json` : toutes les entrées (registre, scénario, décisions, graine) et les empreintes.
`rejouer` recalcule la partie à partir du seul manifeste et compare les empreintes.
"""

from __future__ import annotations

import argparse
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
from ..engine.registre import Registre, chemin_registre_par_defaut

FORMAT_MANIFESTE = 1


# ----------------------------------------------------------------------------------------
# Entrées
# ----------------------------------------------------------------------------------------
def lire_decisions(dossier: Path | None, nb_periodes: int) -> dict[int, dict[str, Any]]:
    decisions: dict[int, dict[str, Any]] = {}
    if dossier is None:
        return decisions
    if not dossier.is_dir():
        raise ErreurMoteur(f"dossier de décisions introuvable : {dossier}")
    for t in range(1, nb_periodes + 1):
        sous = dossier / f"periode-{t}"
        if not sous.is_dir():
            continue
        for fichier in sorted(sous.glob("*.yaml")):
            contenu = yaml.safe_load(fichier.read_text(encoding="utf-8"))
            decisions.setdefault(t, {})[fichier.stem] = contenu if contenu is not None else {}
    return decisions


def executer(registre_texte: str, scenario_texte: str, graine: int, nb_periodes: int, decisions: Mapping[int, Mapping[str, Any]]) -> list[EtatPeriode]:
    base = Registre.depuis_texte(registre_texte)
    try:
        brut = yaml.safe_load(scenario_texte)
    except yaml.YAMLError as exc:
        raise ErreurMoteur(f"scénario illisible : {exc}") from exc
    scenario = module_scenario.depuis_dict(brut, base)
    registre = scenario.registre(base)
    return pipeline.simuler_partie(scenario, registre, graine, nb_periodes, decisions)


# ----------------------------------------------------------------------------------------
# Sorties
# ----------------------------------------------------------------------------------------
def euros(centimes: int) -> str:
    signe = "−" if centimes < 0 else ""
    e = round(abs(centimes) / 100)
    return f"{signe}{e:,}".replace(",", " ") + " €"


def rapport(etats: Sequence[EtatPeriode], scenario_id: str, graine: int) -> str:
    lignes = [
        f"# Rapport de simulation — {scenario_id}",
        "",
        f"Moteur acaStrat {__version__} · graine {graine} · {len(etats) - 1} période(s).",
        "",
        "Modules actifs : contrôle des décisions et budget, environnement, demande de catégorie, perceptions",
        "(apprentissage, publicité, axes de la carte), communication (notoriété, activation), distribution",
        "(couverture des canaux, force commerciale), choix des clients, capacité (plan, effet d'expérience, parc GPU",
        "et cloud, coûts de service), R&D et portefeuille (projets, achèvement, lancer, modifier, retirer),",
        "chiffre d'affaires et contribution. Indice, études, coach et bots arrivent avec les incréments suivants.",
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
        depassements = [(f, v.depassement_force_commerciale) for f, v in sorted(etat.validations.items()) if v.depassement_force_commerciale]
        if depassements:
            lignes += ["", "Dépassements dus à la force commerciale (jamais coupée) : " + ", ".join(f"{f} {euros(d)}" for f, d in depassements) + "."]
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


def ecrire_sorties(sortie: Path, etats: Sequence[EtatPeriode], manifeste: Mapping[str, Any], scenario_id: str, graine: int) -> None:
    sortie.mkdir(parents=True, exist_ok=True)
    for etat in etats:
        (sortie / f"periode-{etat.periode:02d}.json").write_text(json_canonique(etat) + "\n", encoding="utf-8")
    (sortie / "empreintes.txt").write_text("".join(f"{e.periode:02d} {e.empreinte()}\n" for e in etats), encoding="utf-8")
    (sortie / "rapport.md").write_text(rapport(etats, scenario_id, graine), encoding="utf-8")
    (sortie / "manifeste.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------------------
# Commandes
# ----------------------------------------------------------------------------------------
def commande_simuler(args: argparse.Namespace) -> int:
    registre_texte = Path(args.registre or chemin_registre_par_defaut()).read_text(encoding="utf-8")
    scenario_texte = Path(args.scenario).read_text(encoding="utf-8")
    decisions = lire_decisions(Path(args.decisions) if args.decisions else None, args.periodes)
    etats = executer(registre_texte, scenario_texte, args.graine, args.periodes, decisions)
    scenario_id = str((yaml.safe_load(scenario_texte).get("scenario") or {}).get("identifiant", "?"))
    manifeste = {
        "format": FORMAT_MANIFESTE,
        "moteur": __version__,
        "graine": args.graine,
        "periodes": args.periodes,
        "registre": registre_texte,
        "scenario": scenario_texte,
        "decisions": {str(t): d for t, d in sorted(decisions.items())},
        "empreintes": {str(e.periode): e.empreinte() for e in etats},
    }
    ecrire_sorties(Path(args.sortie), etats, manifeste, scenario_id, args.graine)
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
    etats = executer(m["registre"], m["scenario"], m["graine"], m["periodes"], decisions)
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
    s.set_defaults(fonction=commande_simuler)

    r = sous.add_parser("rejouer", help="rejoue une partie depuis son manifeste et compare les empreintes")
    r.add_argument("--manifeste", required=True)
    r.set_defaults(fonction=commande_rejouer)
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
