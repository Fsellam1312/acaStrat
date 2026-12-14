import pytest

from acastrat.engine.decisions import normaliser, reconduction
from acastrat.engine.erreurs import ErreurDecision


def _brut(scenario):
    return scenario.decisions_initiales["F1"]


def test_normalisation(scenario, registre):
    d = normaliser(_brut(scenario), "F1", scenario.marques_de("F1"), registre)
    assert set(d["mix"]) == {"F1-D-01", "F1-D-02"}
    assert d["force_commerciale"]["F1-D-02"]["etp_grands_comptes"] == 12
    assert d["etudes"] == [] and d["initiatives"] == []


@pytest.mark.parametrize(
    "modif, chemin",
    [
        (lambda d: d["mix"].pop("F1-D-02"), "mix.F1-D-02"),
        (lambda d: d["mix"]["F1-D-01"].update(prix=-1), "mix.F1-D-01.prix"),
        (lambda d: d["mix"]["F1-D-01"]["pub"].update(segments={"grand_public": 0.5}), "mix.F1-D-01.pub.segments"),
        (lambda d: d["mix"]["F1-D-01"]["pub"].update(part_recherche=0.9), "mix.F1-D-01.pub.part_recherche"),
        (lambda d: d.update(etudes=[{"type": "E3", "marche": "dialoq", "renforce": True}]), "etudes[0].renforce"),
        (lambda d: d.update(etudes=[{"type": "E99", "marche": "dialoq"}]), "etudes[0].type"),
        (lambda d: d.update(initiatives=[{"type": "partenaires", "marque": "F2-D-01"}]), "initiatives[0].marque"),
        (lambda d: d.update(portefeuille=[{"marque": "F1-D-01", "action": "vendre"}]), "portefeuille[0].action"),
            (lambda d: d.update(portefeuille=[{"marque": "F1-D-01", "action": "retirer", "projet": "x"}]), "portefeuille[0]"),
            (lambda d: d.update(rd=[{"projet": "F1-PD-009", "budget": 1, "faisabilite": True}]), "rd[0]"),
        (lambda d: d.update(inconnu=1), "decisions"),
    ],
)
def test_decisions_invalides(scenario, registre, modif, chemin):
    import copy

    d = copy.deepcopy(_brut(scenario))
    modif(d)
    with pytest.raises(ErreurDecision) as exc:
        normaliser(d, "F1", scenario.marques_de("F1"), registre)
    assert exc.value.chemin == chemin


def test_reconduction(scenario, registre):
    d = normaliser(_brut(scenario), "F1", scenario.marques_de("F1"), registre)
    d["etudes"] = [{"type": "E1", "marche": "dialoq", "renforce": False}]
    d["rd"] = [{"projet": "P1", "budget": 1e6, "faisabilite": True, "nouveau": True},
               {"projet": "P0", "budget": 5e5, "faisabilite": True, "nouveau": False}]
    r = reconduction(d)
    assert r["etudes"] == []
    # un projet créé à la période précédente est poursuivi avec le même budget, sans étude
    assert r["rd"] == [{"projet": "P1", "budget": 1e6}, {"projet": "P0", "budget": 5e5}]
    # seuls les projets encore en cours sont poursuivis
    assert reconduction(d, {"P0"})["rd"] == [{"projet": "P0", "budget": 5e5}]
    assert r["mix"] == d["mix"]
