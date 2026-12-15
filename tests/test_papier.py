"""Jalon PP1 : classeurs Excel de décisions, rapports d'équipe et partie « papier » tour par tour (journal D29)."""

import json
import shutil
from pathlib import Path

import pytest
import yaml
from openpyxl import load_workbook

from acastrat.engine import pipeline
from acastrat.engine.decisions import normaliser
from acastrat.engine.erreurs import ErreurDecision
from acastrat.engine.graines import Graines
from acastrat.engine.registre import chemin_registre_par_defaut
from acastrat.engine.tournoi import controler_decisions
from acastrat.outils.classeur_decisions import (
    ErreurClasseur,
    ecrire_classeur_decisions,
    formulaire,
    lire_classeur_decisions,
)
from acastrat.outils.cli import charger_partie, main

from .conftest import SCENARIO_TEST


@pytest.fixture(scope="module")
def partie():
    scenario, registre = charger_partie(Path(chemin_registre_par_defaut()).read_text(encoding="utf-8"), SCENARIO_TEST.read_text(encoding="utf-8"))
    etats = pipeline.simuler_partie(scenario, registre, 3, 1, {}, {})
    return scenario, registre, etats


def _modifier(chemin, modifications):
    wb = load_workbook(chemin)
    for feuille, cellule, valeur in modifications:
        wb[feuille][cellule] = valeur
    wb.save(chemin)


def _ligne(chemin, feuille, colonne_a, *autres):
    """Numéro de la ligne dont la colonne A vaut `colonne_a` (et les colonnes suivantes `autres`)."""
    ws = load_workbook(chemin)[feuille]
    for r in range(4, ws.max_row + 1):
        if [ws.cell(r, j + 1).value for j in range(1 + len(autres))] == [colonne_a, *autres]:
            return r
    raise AssertionError(f"ligne {colonne_a} {autres} absente de {feuille}")


def test_classeur_aller_retour_redonne_la_reconduction(tmp_path, partie):
    scenario, registre, etats = partie
    f = formulaire(etats[1], "F1", registre, scenario)
    chemin = tmp_path / "F1.xlsx"
    ecrire_classeur_decisions(chemin, f, registre)
    lecture = lire_classeur_decisions(chemin, registre)
    assert (lecture.entreprise, lecture.periode, lecture.empreinte) == ("F1", 2, etats[1].empreinte())
    marques = {b: k for b, (k, _) in f.marques.items()}
    assert normaliser(lecture.decisions, "F1", marques, registre) == normaliser(f.defaut, "F1", marques, registre)
    assert lecture.journal is None


def test_classeur_ne_montre_rien_des_concurrents(tmp_path, partie):
    scenario, registre, etats = partie
    chemin = tmp_path / "F1.xlsx"
    ecrire_classeur_decisions(chemin, formulaire(etats[1], "F1", registre, scenario), registre)
    textes = [str(c.value) for ws in load_workbook(chemin) for row in ws.iter_rows() for c in row if c.value is not None]
    assert not [t for t in textes if any(f"{g}-" in t for g in ("F2", "F3", "F4"))]


def test_erreurs_rapportees_a_la_feuille_et_a_la_cellule(tmp_path, partie):
    scenario, registre, etats = partie
    f = formulaire(etats[1], "F1", registre, scenario)
    chemin = tmp_path / "F1.xlsx"
    ecrire_classeur_decisions(chemin, f, registre)
    ligne_etude = _ligne(chemin, "Études", "E1")
    _modifier(chemin, [("Études", f"E{ligne_etude}", "peut-être"), ("Médias", "C4", 0.9), ("Mix", "H4", "beaucoup")])
    with pytest.raises(ErreurClasseur) as exc:
        lire_classeur_decisions(chemin, registre)
    messages = "\n".join(exc.value.messages)
    assert f"feuille « Études », cellule E{ligne_etude} : « oui » ou « non » attendu" in messages
    assert "feuille « Mix », cellule H4 : un nombre est attendu" in messages
    assert "feuille « Médias », marque F1-D-01 : la répartition totalise" in messages

    ecrire_classeur_decisions(chemin, f, registre)
    _modifier(chemin, [("Mix", "D4", 150)])
    lecture = lire_classeur_decisions(chemin, registre)
    erreur, _ = controler_decisions(etats[1], "F1", lecture.decisions, scenario, registre, Graines(3))
    assert erreur is None  # écrêté (variation), pas refusé
    # Erreur du contrôle de l'étape 0 rapportée à la cellule la plus précise connue.
    assert lecture.localiser(ErreurDecision("mix.F1-D-01.prix", "prix sous le coût")) == "feuille « Mix », cellule D4 : prix sous le coût"
    assert lecture.localiser(ErreurDecision("mix.F1-D-02.pub.segments.pme", "x")).startswith("feuille « Cibles pub », cellule C")
    assert lecture.localiser(ErreurDecision("rd", "trop de projets")) == "feuille « R&D en cours » : trop de projets"


def test_saisies_tolerantes(tmp_path, partie):
    scenario, registre, etats = partie
    chemin = tmp_path / "F1.xlsx"
    ecrire_classeur_decisions(chemin, formulaire(etats[1], "F1", registre, scenario), registre)
    _modifier(chemin, [("Mix", "D4", "199,50 €"), ("Mix", "I4", "4 %"), ("Journal", "A4", "part_valeur"), ("Journal", "B4", "F1-D-02"),
                       ("Journal", "C4", 19), ("Journal", "D4", "17 %"), ("Journal", "E4", 21)])
    lecture = lire_classeur_decisions(chemin, registre)
    assert lecture.decisions["mix"]["F1-D-01"]["prix"] == 199.5
    assert lecture.decisions["mix"]["F1-D-01"]["pub"]["part_recherche"] == pytest.approx(0.04)
    assert lecture.journal == {"previsions": [{"indicateur": "part_valeur", "valeur": 0.19, "marque": "F1-D-02", "intervalle": [0.17, 0.21]}]}


def test_partie_papier_complete(tmp_path, capsys):
    d = tmp_path / "partie"
    assert main(["papier", "preparer", "--scenario", str(SCENARIO_TEST), "--periodes", "3", "--graine", "5",
                 "--bots", "F2=volume:normal,F3=defenseur:normal", "--partie", str(d)]) == 0
    assert sorted(p.name for p in (d / "periode-1").iterdir()) == ["F1.xlsx", "F4.xlsx"]
    assert (d / "rapports" / "F1" / "rapport-periode-00.xlsx").is_file()

    # Période 1 : F1 baisse un prix, commande deux études, crée un projet et tient son journal ; F4 ne change rien.
    c1 = d / "periode-1" / "F1.xlsx"
    e1, e5 = _ligne(c1, "Études", "E1", "Enquête consommateurs", "dialoq"), _ligne(c1, "Études", "E5", "Échelles sémantiques", "dialoq")
    _modifier(c1, [("Mix", "D4", 180), ("Études", f"E{e1}", "oui"), ("Études", f"E{e5}", "oui"), ("Études", f"F{e5}", "oui"),
                   ("Nouveaux projets Dialoq", "B4", "Zéphyr"), ("Nouveaux projets Dialoq", "C4", 6), ("Nouveaux projets Dialoq", "D4", 7),
                   ("Nouveaux projets Dialoq", "E4", 5), ("Nouveaux projets Dialoq", "F4", 64), ("Nouveaux projets Dialoq", "G4", 6),
                   ("Nouveaux projets Dialoq", "I4", 2000000), ("Journal", "A4", "ventes"), ("Journal", "B4", "F1-D-01"),
                   ("Journal", "C4", 230000)])
    capsys.readouterr()
    assert main(["papier", "tour", "--partie", str(d)]) == 0
    assert "Période 1 simulée" in capsys.readouterr().out
    soumis = yaml.safe_load((d / "periode-1" / "F1.yaml").read_text(encoding="utf-8"))
    assert soumis["mix"]["F1-D-01"]["prix"] == 180
    assert soumis["etudes"] == [{"type": "E1", "marche": "dialoq", "renforce": False}, {"type": "E5", "marche": "dialoq", "renforce": True}]
    assert soumis["rd"][0]["projet"] == "F1-PD-003" and soumis["rd"][0]["nom"] == "Zéphyr"
    assert yaml.safe_load((d / "periode-1" / "journal.yaml").read_text(encoding="utf-8"))["F1"]["previsions"][0]["valeur"] == 230000
    assert not (d / "periode-1" / "F4.yaml").exists() or yaml.safe_load((d / "periode-1" / "F4.yaml").read_text(encoding="utf-8"))
    rapport = load_workbook(d / "rapports" / "F1" / "rapport-periode-01.xlsx")
    assert {"Synthèse", "Marchés", "Comptes", "Études", "Décomposition"} <= set(rapport.sheetnames)
    assert any(c.value and str(c.value).startswith("E5 — Échelles sémantiques") for row in rapport["Études"].iter_rows() for c in row)

    # Un classeur périmé (celui de la période 1) déposé pour la période 2 est refusé, sans rien simuler.
    shutil.copyfile(c1, d / "periode-2" / "F4.xlsx")
    assert main(["papier", "tour", "--partie", str(d)]) == 2
    assert "est le classeur de F1 pour la période 1" in capsys.readouterr().err
    cfg = yaml.safe_load((d / "partie.yaml").read_text(encoding="utf-8"))
    assert cfg["periode_courante"] == 1

    # Période 2 : F1 lance la marque issue de son projet achevé ; F4 rend un classeur propre.
    from acastrat.outils import papier
    from acastrat.outils.cli import charger_partie as charger

    scenario, registre = charger((d / "registre.yaml").read_text(encoding="utf-8"), (d / "scenario.yaml").read_text(encoding="utf-8"))
    partie_1, _, _, _ = papier._simuler(d, cfg, 1)
    ecrire_classeur_decisions(d / "periode-2" / "F4.xlsx", formulaire(partie_1.etats[1], "F4", registre, scenario), registre)
    c2 = d / "periode-2" / "F1.xlsx"
    mix = _ligne(c2, "Mix", "F1-D-03")
    modifications = [("Portefeuille", "A4", "lancer"), ("Portefeuille", "C4", "F1-PD-003"), ("Portefeuille", "D4", "Zéphyr"),
                     ("Portefeuille", "E4", "dialoq"), ("Mix", f"D{mix}", 260), ("Mix", f"G{mix}", 150000), ("Mix", f"H{mix}", 1500000),
                     ("Force commerciale", f"D{_ligne(c2, 'Force commerciale', 'F1-D-03')}", 200000)]
    modifications += [("Cibles pub", f"C{_ligne(c2, 'Cibles pub', 'F1-D-03', s)}", 0.5) for s in ("independants", "pme")]
    modifications += [("Médias", f"C{_ligne(c2, 'Médias', 'F1-D-03', m)}", 0.5) for m in ("digital_payant", "contenus")]
    _modifier(c2, modifications)
    assert main(["papier", "tour", "--partie", str(d)]) == 0
    f1 = json.loads((d / "resultats" / "equipes" / "F1" / "periode-02.json").read_text(encoding="utf-8"))
    assert "F1-D-03" in f1["actualites"]["lancements"]
    ventes = f1["decomposition"]["indicateurs"]["F1-D-03:sieges"]
    assert ventes["avant"] == 0 and ventes["apres"] > 0
    assert ventes["herite"] + ventes["decisions"] + ventes["concurrents"] + ventes["environnement"] == pytest.approx(ventes["apres"], abs=2)

    # Période 3 (classeurs reconduits), fin de partie, rejeu du manifeste.
    capsys.readouterr()
    assert main(["papier", "tour", "--partie", str(d)]) == 0
    assert "Partie terminée" in capsys.readouterr().out
    assert not (d / "periode-4").exists()
    assert main(["papier", "tour", "--partie", str(d)]) == 2
    assert main(["rejouer", "--manifeste", str(d / "resultats")]) == 0
    assert "Rejeu identique sur 4 état(s)" in capsys.readouterr().out
    assert sorted(p.name for p in (d / "rapports" / "F4").iterdir()) == [
        "rapport-periode-00.xlsx", "rapport-periode-01.xlsx", "rapport-periode-02.xlsx", "rapport-periode-03.xlsx", "rapport.md"]


def test_historique_modifie_detecte(tmp_path, capsys):
    d = tmp_path / "partie"
    assert main(["papier", "preparer", "--scenario", str(SCENARIO_TEST), "--periodes", "2", "--graine", "5",
                 "--bots", "F2=reconduction,F3=reconduction,F4=reconduction", "--partie", str(d)]) == 0
    _modifier(d / "periode-1" / "F1.xlsx", [("Mix", "D4", 185)])
    assert main(["papier", "tour", "--partie", str(d)]) == 0
    chemin = d / "periode-1" / "F1.yaml"
    decisions = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    decisions["mix"]["F1-D-01"]["prix"] = 186
    chemin.write_text(yaml.safe_dump(decisions, allow_unicode=True), encoding="utf-8")
    capsys.readouterr()
    assert main(["papier", "tour", "--partie", str(d)]) == 2
    assert "ne correspond plus" in capsys.readouterr().err


def test_preparer_refuse_un_dossier_existant(tmp_path, capsys):
    d = tmp_path / "partie"
    args = ["papier", "preparer", "--scenario", str(SCENARIO_TEST), "--periodes", "2", "--graine", "5", "--partie", str(d)]
    assert main(args) == 0
    assert sorted(p.name for p in (d / "periode-1").iterdir()) == ["F1.xlsx", "F2.xlsx", "F3.xlsx", "F4.xlsx"]
    assert main(args) == 2
    assert "contient déjà une partie" in capsys.readouterr().err
