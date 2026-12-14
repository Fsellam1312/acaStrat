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
        "empreintes.txt", "manifeste.json", "periode-00.json", "periode-01.json", "periode-02.json", "periode-03.json", "rapport.md",
        "rapports.xlsx",
    ]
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
