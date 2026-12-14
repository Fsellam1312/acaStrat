from pathlib import Path

import pytest

from acastrat.engine import scenario as module_scenario
from acastrat.engine.registre import Registre

RACINE = Path(__file__).resolve().parents[1]
SCENARIO_TEST = RACINE / "scenarios" / "test-minimal.yaml"


@pytest.fixture(scope="session")
def registre_base() -> Registre:
    return Registre.charger()


@pytest.fixture(scope="session")
def scenario(registre_base):
    return module_scenario.charger(SCENARIO_TEST, registre_base)


@pytest.fixture(scope="session")
def registre(scenario, registre_base) -> Registre:
    return scenario.registre(registre_base)
