import json

from acastrat.outils.cli import main

from .conftest import SCENARIO_TEST


def _simuler(tmp_path, *extra):
    sortie = tmp_path / "sortie"
    code = main(["simuler", "--scenario", str(SCENARIO_TEST), "--periodes", "3", "--graine", "5", "--sortie", str(sortie), *extra])
    assert code == 0
    return sortie


def test_simuler_puis_rejouer(tmp_path, capsys):
    dec = tmp_path / "decisions" / "periode-2"
    dec.mkdir(parents=True)
    (dec / "F3.yaml").write_text(
        "mix:\n"
        "  F3-D-01: {prix: 22.0, plan_capacite: 400000}\n"
        "  F3-D-02: {prix: 44.0, plan_capacite: 150000}\n"
        "etudes:\n  - {type: E2, marche: dialoq}\n",
        encoding="utf-8",
    )
    sortie = _simuler(tmp_path, "--decisions", str(tmp_path / "decisions"))
    assert sorted(p.name for p in sortie.iterdir()) == [
        "console", "empreintes.txt", "equipes", "manifeste.json", "periode-00.json", "periode-01.json", "periode-02.json",
        "periode-03.json", "rapport.md", "rapports.xlsx",
    ]
    assert sorted(p.name for p in (sortie / "equipes").iterdir()) == ["F1", "F2", "F3", "F4"]
    f3 = json.loads((sortie / "equipes" / "F3" / "periode-02.json").read_text(encoding="utf-8"))
    assert [e["type"] for e in f3["etudes"]] == ["E2"]
    assert f3["decomposition"]["visibilite"] == "exact_declare"
    assert "Décomposition causale" in (sortie / "equipes" / "F3" / "rapport.md").read_text(encoding="utf-8")
    assert (sortie / "console" / "decomposition.json").is_file()
    manifeste = json.loads((sortie / "manifeste.json").read_text(encoding="utf-8"))
    assert manifeste["decisions"]["2"]["F3"]["etudes"] == [{"type": "E2", "marche": "dialoq"}]
    assert "| F3 | soumises |" in (sortie / "rapport.md").read_text(encoding="utf-8")
    capsys.readouterr()
    assert main(["rejouer", "--manifeste", str(sortie)]) == 0
    assert "identique" in capsys.readouterr().out


def test_rejeu_detecte_une_alteration(tmp_path, capsys):
    sortie = _simuler(tmp_path)
    chemin = sortie / "manifeste.json"
    m = json.loads(chemin.read_text(encoding="utf-8"))
    m["graine"] = 6  # sans effet en E1 (aucun aléa) : on altère plutôt une décision
    m["decisions"] = {"1": {"F1": {"mix": {"F1-D-01": {"prix": 21.0}, "F1-D-02": {"prix": 45.0}}}}}
    chemin.write_text(json.dumps(m), encoding="utf-8")
    assert main(["rejouer", "--manifeste", str(chemin)]) == 1
    assert "NON identique" in capsys.readouterr().out


def test_erreur_lisible(tmp_path, capsys):
    dec = tmp_path / "d" / "periode-1"
    dec.mkdir(parents=True)
    (dec / "F1.yaml").write_text("mix: {}\n", encoding="utf-8")
    code = main(["simuler", "--scenario", str(SCENARIO_TEST), "--periodes", "1", "--graine", "1",
                 "--decisions", str(tmp_path / "d"), "--sortie", str(tmp_path / "s")])
    assert code == 2
    assert "erreur : mix.F1-D-01" in capsys.readouterr().err


def test_empreintes_identiques_entre_deux_executions(tmp_path):
    a = _simuler(tmp_path / "a")
    b = _simuler(tmp_path / "b")
    assert (a / "empreintes.txt").read_text() == (b / "empreintes.txt").read_text()
    assert (a / "periode-03.json").read_bytes() == (b / "periode-03.json").read_bytes()


def test_journal_et_sorties_d_equipe(tmp_path):
    dec = tmp_path / "decisions" / "periode-1"
    dec.mkdir(parents=True)
    (dec / "journal.yaml").write_text(
        "F2:\n  previsions:\n"
        "    - {indicateur: ventes, marque: F2-D-01, valeur: 100000, intervalle: [80000, 120000]}\n",
        encoding="utf-8",
    )
    sortie = tmp_path / "sortie"
    assert main(["simuler", "--scenario", str(SCENARIO_TEST), "--periodes", "1", "--graine", "5", "--sortie", str(sortie),
                 "--decisions", str(tmp_path / "decisions")]) == 0
    f2 = json.loads((sortie / "equipes" / "F2" / "periode-01.json").read_text(encoding="utf-8"))
    assert f2["journal"]["previsions"][0]["marque"] == "F2-D-01"
    assert "erreur_relative" in f2["journal"]["previsions"][0]
    f2_0 = json.loads((sortie / "equipes" / "F2" / "periode-00.json").read_text(encoding="utf-8"))
    assert sorted({e["type"] for e in f2_0["etudes"]}) == ["E1", "E14", "E2", "E4"]  # études gratuites de la période 0
    manifeste = json.loads((sortie / "manifeste.json").read_text(encoding="utf-8"))
    assert "F2" in manifeste["journal"]["1"]
    assert "F2" not in manifeste["decisions"].get("1", {})  # le journal n'est pas un jeu de décisions


def test_simuler_avec_bots_puis_rejouer(tmp_path, capsys):
    """Les décisions des bots sont écrites dans le manifeste : le rejeu n'appelle pas les bots."""
    sortie = _simuler(tmp_path, "--bots", "F2=volume:normal,F3=defenseur:expert,F4=aleatoire:3")
    manifeste = json.loads((sortie / "manifeste.json").read_text(encoding="utf-8"))
    assert manifeste["bots"] == {"F2": "Volume/Normal", "F3": "Défenseur/Expert", "F4": "aleatoire:3"}
    assert set(manifeste["decisions"]["1"]) == {"F2", "F3", "F4"}
    raisonnement = (sortie / "console" / "bots" / "F3.md").read_text(encoding="utf-8")
    assert "## Décisions pour la période 3" in raisonnement
    assert not (sortie / "equipes" / "F3" / "bots").exists()  # le raisonnement reste en console
    capsys.readouterr()
    assert main(["rejouer", "--manifeste", str(sortie)]) == 0
    assert "Rejeu identique" in capsys.readouterr().out


def test_tournoi(tmp_path, capsys):
    sortie = tmp_path / "tournoi"
    code = main(["tournoi", "--scenario", str(SCENARIO_TEST), "--parties", "2", "--periodes", "2", "--processus", "1",
                 "--sortie", str(sortie)])
    assert code == 0
    t = json.loads((sortie / "tournoi.json").read_text(encoding="utf-8"))
    assert t["synthese"]["rejets"] == 0 and t["synthese"]["decisions"] == 2 * 2 * 4
    assert sum(p["parties"] for p in t["synthese"]["places"].values()) == 8
    assert "# Tournoi de bots — 2 parties de 2 périodes" in (sortie / "tournoi.md").read_text(encoding="utf-8")
    capsys.readouterr()
    assert main(["tournoi", "--scenario", str(SCENARIO_TEST), "--parties", "1", "--periodes", "1", "--composition", "fixe",
                 "--places", "F1=pirate", "--sortie", str(sortie)]) == 2
    assert "archétype inconnu" in capsys.readouterr().err


def test_evenement_de_la_console_puis_rejouer(tmp_path, capsys):
    """E10 : un événement annoncé par la console (`console.yaml`) est publié et rejoué à l'identique."""
    dec = tmp_path / "decisions" / "periode-1"
    dec.mkdir(parents=True)
    (dec / "console.yaml").write_text(
        "- {type: evenement, code: EV-REG, marche: dialoq, attribut: securite, seuil: 6, periode_effet: 3}\n", encoding="utf-8")
    sortie = _simuler(tmp_path, "--decisions", str(tmp_path / "decisions"))
    etat = json.loads((sortie / "periode-03.json").read_text(encoding="utf-8"))
    assert [e["code"] for e in etat["sous_etats"]["env"]["evenements"]] == ["EV-REG"]
    f1 = (sortie / "equipes" / "F1" / "periode-01.json").read_text(encoding="utf-8")
    assert "EV-REG" in f1 and "CO-REG" in f1
    capsys.readouterr()
    assert main(["rejouer", "--manifeste", str(sortie)]) == 0
    assert "identique" in capsys.readouterr().out
