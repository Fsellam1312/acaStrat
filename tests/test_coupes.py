"""Coupes budgétaires automatiques (M08 §4.4)."""

from hypothesis import given, settings
from hypothesis import strategies as st

from acastrat.engine.etat import LigneEngagement
from acastrat.engine.modules.m08_finance import NON_COUPABLES, ORDRE_COUPES, couper

CATEGORIES = ["media", "recherche_pub", "budget_app", "budget_direct", "force_commerciale", "recrutement",
              "initiative", "etude", "rd", "faisabilite"]
RANG = {c: i for i, (cats, _mode) in enumerate(ORDRE_COUPES) for c in cats}


def L(categorie, montant, ordre=0, ref=None):
    return LigneEngagement(categorie, ref or f"{categorie}:{ordre}", None, montant, ordre)


def test_sans_depassement_rien_n_est_coupe():
    lignes = [L("media", 100), L("etude", 50)]
    apres, coupes, depassement = couper(lignes, 200)
    assert apres == lignes and coupes == [] and depassement == 0


def test_ordre_et_prorata():
    lignes = [L("media", 600, ref="a"), L("media", 400, ref="b"), L("recherche_pub", 100), L("etude", 300, 0), L("etude", 200, 1)]
    apres, coupes, _ = couper(lignes, 1100)  # total 1600, excédent 500 : pris sur les médias, au prorata
    assert [l.montant for l in apres] == [300, 200, 100, 300, 200]
    apres, _, _ = couper(lignes, 300)  # médias, recherche, puis études de la dernière à la première
    assert [l.montant for l in apres] == [0, 0, 0, 300, 0]


def test_etudes_coupees_entieres_de_la_derniere_a_la_premiere():
    lignes = [L("etude", 300, 0), L("etude", 200, 1), L("etude", 100, 2)]
    apres, coupes, _ = couper(lignes, 450)
    assert [l.montant for l in apres] == [300, 0, 0]
    assert [c["ref"] for c in coupes] == ["etude:2", "etude:1"]


def test_force_commerciale_jamais_coupee():
    lignes = [L("force_commerciale", 900), L("recrutement", 300), L("media", 100)]
    apres, _, depassement = couper(lignes, 1000)
    assert [l.montant for l in apres] == [900, 300, 0]
    assert depassement == 200


lignes_st = st.lists(
    st.tuples(st.sampled_from(CATEGORIES), st.integers(0, 10**9)), min_size=1, max_size=25
).map(lambda xs: [L(c, m, i, f"{c}:{i}") for i, (c, m) in enumerate(xs)])


@settings(max_examples=300)
@given(lignes_st, st.integers(0, 10**10))
def test_proprietes_des_coupes(lignes, budget):
    apres, coupes, depassement = couper(lignes, budget)
    total_apres = sum(l.montant for l in apres)
    incompressible = sum(l.montant for l in lignes if l.categorie in NON_COUPABLES)
    assert all(l.montant >= 0 for l in apres)
    assert all(a.montant <= b.montant for a, b in zip(apres, lignes))
    assert total_apres <= max(budget, incompressible)
    assert depassement == max(0, incompressible - budget)
    assert sum(c["montant"] for c in coupes) == sum(l.montant for l in lignes) - total_apres
    # on ne coupe un rang que si tous les rangs précédents sont épuisés
    rangs_coupes = [RANG[c["categorie"]] for c in coupes]
    for r in set(rangs_coupes):
        for a in apres:
            if a.categorie in RANG and RANG[a.categorie] < r:
                assert a.montant == 0
    # sans dépassement initial, rien n'est coupé
    if sum(l.montant for l in lignes) <= budget:
        assert coupes == []
