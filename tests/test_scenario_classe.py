"""Scénario de classe à départ identique (D33) : équité stricte et cohérence économique de la période 1."""

import pytest

from acastrat.engine import scenario as module_scenario
from acastrat.engine.tournoi import jouer_partie

from .conftest import RACINE

SCENARIO_CLASSE = RACINE / "scenarios" / "classe-depart-identique.yaml"


@pytest.fixture(scope="module")
def partie(registre_base):
    sc = module_scenario.charger(SCENARIO_CLASSE, registre_base)
    reg = sc.registre(registre_base)
    places = {f: "reconduction" for f in sc.ids_entreprises()}
    return sc, reg, jouer_partie(sc, reg, 1, 2, places)


def test_cinq_entreprises_aux_marques_identiques(partie):
    sc, _, _ = partie
    assert len(sc.ids_entreprises()) == 5
    profils = {}
    for m in sc.marques:
        rang = m.id.rsplit("-", 1)[1]
        profil = (dict(m.attributs), m.intensite_base, m.sieges_cumules, dict(m.notoriete))
        profils.setdefault(rang, profil)
        assert profils[rang] == profil, m.id


def test_reconduction_strictement_equitable(partie):
    sc, _, r = partie
    for t in (1, 2):
        fi = r.etats[t].sous_etat("finance")
        indices = {round(fi.indice[f], 6) for f in sc.ids_entreprises()}
        assert len(indices) == 1, (t, indices)
    final = {round(x["indice"], 6) for x in r.final.values()}
    assert len(final) == 1


def test_economie_de_la_periode_1(partie):
    sc, reg, r = partie
    fi = r.etats[1].sous_etat("finance")
    budget_min = reg.valeur("m08.budget_min")
    budget_max = reg.valeur("m08.budget_max")
    for f in sc.ids_entreprises():
        c = fi.comptes[f]
        ca = c.division["chiffre_affaires"]
        cavm = sum(x["contribution_avant_marketing"] for x in c.par_marque.values())
        assert 0.50 <= cavm / ca <= 0.65  # marge après coût de service (protocole §3.2)
        assert budget_min * 100 < fi.budget_suivant[f] < budget_max * 100  # centimes
