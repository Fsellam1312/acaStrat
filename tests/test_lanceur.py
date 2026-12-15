"""Lanceur du poste de l'enseignant (Phase 3, incrément P5) : ressources, port libre, contrôle d'une période complète."""

import socket

from acastrat import lanceur


def test_ressources_trouvees_hors_executable():
    r = lanceur.dossier_ressources()
    assert (r / "scenarios" / "classe-depart-identique.yaml").is_file()
    assert (r / "docs" / "07-registre-parametres.yaml").is_file()
    assert not lanceur.fige()
    assert str(lanceur.dossier_donnees_par_defaut()) == "donnees"


def test_port_occupe_evite():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupe:
        occupe.bind(("127.0.0.1", 0))
        occupe.listen()
        port = occupe.getsockname()[1]
        assert lanceur.port_libre(port, hote="127.0.0.1") != port


def test_scenario_de_controle():
    assert lanceur.scenario_de_controle(["a.yaml", "classe-depart-identique.yaml"]) == "classe-depart-identique.yaml"
    assert lanceur.scenario_de_controle(["test-minimal.yaml"]) == "test-minimal.yaml"


def test_verification_complete(tmp_path, capsys):
    """Ce que l'intégration continue exécute avec `acaStrat.exe --verifier` : une période jouée de bout en bout,
    calcul dans un processus séparé compris."""
    assert lanceur.main(["--verifier", "--port", "8790", "--donnees", str(tmp_path)]) == 0
    sortie = capsys.readouterr().out
    assert "Contrôle réussi" in sortie and "ÉCHEC" not in sortie
    assert (tmp_path / "acastrat.sqlite").is_file()
