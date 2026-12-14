import copy

import pytest
import yaml

from acastrat.engine import scenario as module_scenario
from acastrat.engine.erreurs import ErreurScenario

from .conftest import SCENARIO_TEST


@pytest.fixture
def brut():
    return yaml.safe_load(SCENARIO_TEST.read_text(encoding="utf-8"))


def test_scenario_de_test(scenario):
    assert scenario.ids_entreprises() == ["F1", "F2", "F3", "F4"]
    assert len(scenario.marques) == 8
    assert scenario.marques_de("F1") == {"F1-D-01": "dialoq", "F1-D-02": "dialoq"}


@pytest.mark.parametrize(
    "modif, message",
    [
        (lambda b: b["entreprises"].pop(), "entre 4 et 6"),
        (lambda b: b["entreprises"].__setitem__(1, {"id": "F7"}), "F2"),
        (lambda b: b["marques"].append({"id": "F1-X-09"}), "invalide"),
        (lambda b: b["marques"].append({"id": "F1-D-01"}), "double"),
        (lambda b: b["marques"].extend(dict(b["marques"][0], id=f"F1-D-1{i}") for i in range(4)), "plus de 5"),
        (lambda b: b["marques"][0]["attributs"].update(memoire=5000), "hors de la plage"),
        (lambda b: b["marques"][0].update(notoriete=1.5), "notoriete"),
        (lambda b: b["decisions_initiales"].pop("F4"), "un jeu par entreprise"),
        (lambda b: b.update(inconnu=1), "inconnue"),
    ],
)
def test_scenarios_invalides(registre_base, brut, modif, message):
    b = copy.deepcopy(brut)
    modif(b)
    with pytest.raises(ErreurScenario, match=message):
        module_scenario.depuis_dict(b, registre_base)


def test_surcharge_interdite(registre_base, brut):
    b = copy.deepcopy(brut)
    b["surcharges"]["partie.nb_entreprises"] = 6
    s = module_scenario.depuis_dict(b, registre_base)
    with pytest.raises(ErreurScenario, match="surcharges invalides"):
        s.registre(registre_base)


def test_version_du_registre(registre_base, brut):
    b = copy.deepcopy(brut)
    b["scenario"]["version_registre"] = "9.9"
    with pytest.raises(ErreurScenario, match="9.9"):
        module_scenario.depuis_dict(b, registre_base).registre(registre_base)
