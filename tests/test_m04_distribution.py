"""M04 : distribution et force commerciale (fiche M04 §8, critères d'acceptation de l'incrément E4)."""

import copy
import dataclasses
import math
from itertools import pairwise

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from acastrat.engine import pipeline
from acastrat.engine.etat import figer
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m04_distribution as m4
from acastrat.engine.monnaie import en_centimes, multiplier

PRO = "F1-D-02"
GP = "F1-D-01"
CANAUX = ("app", "grands_comptes", "integrateurs")


@pytest.fixture(scope="module")
def etat0(scenario, registre):
    return pipeline.etat_initial(scenario, registre, Graines(1))


def entree(**changements):
    base = m4.EntreeCouverture(
        etp_effectifs={"grands_comptes": 12.0, "integrateurs": 8.0},
        etp={"grands_comptes": 12, "integrateurs": 8},
        pression_pub=7.0,
        pull={"app": 0.1, "grands_comptes": 0.1, "integrateurs": 0.1},
        budget_app=100_000.0,
        cpe_digital=8.0,
        habitants=5_400_000.0,
        partenaires=0.0,
        marge_avant={"app": 100.0, "grands_comptes": 0.0, "integrateurs": 60.0},
        marge={"app": 100.0, "grands_comptes": 0.0, "integrateurs": 60.0},
        part_direct_b2b=0.2,
    )
    return dataclasses.replace(base, **changements)


def _decisions(scenario, modifier, nb):
    decisions = {}
    for t in range(1, nb + 1):
        d = {f: copy.deepcopy(dict(scenario.decisions_initiales[f])) for f in scenario.ids_entreprises()}
        modifier(d, t)
        decisions[t] = d
    return decisions


def _effectif(entreprise, marque, gc=None, integ=None, depuis=1):
    def modifier(d, t):
        if t < depuis:
            return
        fc = dict(d[entreprise]["force_commerciale"][marque])
        if gc is not None:
            fc["etp_grands_comptes"] = gc
        if integ is not None:
            fc["etp_integrateurs"] = integ
        d[entreprise]["force_commerciale"][marque] = fc
    return modifier


def _demande(etat, marque):
    return sum(x for d in etat.sous_etat("marche").demande[marque].values() for x in d.values())


# ----------------------------------------------------------------------------------------
# Période 0
# ----------------------------------------------------------------------------------------
def test_periode_0_couverture_stationnaire(registre, etat0):
    d = etat0.sous_etat("distribution")
    for cov in d.couverture.values():
        assert cov["direct"] == 1.0
        for c in CANAUX:
            assert 0.0 <= cov[c] <= registre.groupe("m04.canaux")[c]["couverture_max"]
    # Les marques professionnelles (12 ETP grands comptes) sont bien mieux couvertes en grands comptes.
    assert d.couverture[PRO]["grands_comptes"] > 3 * d.couverture[GP]["grands_comptes"]
    assert d.mouvements == {} and all(v == 1.0 for v in d.productivite.values())


# ----------------------------------------------------------------------------------------
# §8 Bornes et monotonies
# ----------------------------------------------------------------------------------------
@settings(max_examples=60, deadline=None)
@given(
    precedente=st.floats(0.0, 1.0),
    etp=st.integers(0, 200),
    pub=st.floats(0.0, 100.0),
    pull=st.floats(0.0, 1.0),
    budget=st.floats(0.0, 1e7),
    baisse=st.floats(0.0, 0.9),
    direct=st.floats(0.0, 1.0),
)
def test_bornes(registre, precedente, etp, pub, pull, budget, baisse, direct):
    e = entree(
        etp_effectifs={"grands_comptes": float(etp), "integrateurs": float(etp)},
        etp={"grands_comptes": etp, "integrateurs": etp},
        pression_pub=pub,
        pull={c: pull for c in CANAUX},
        budget_app=budget,
        marge={"app": 100.0 * (1 - baisse), "grands_comptes": 0.0, "integrateurs": 60.0 * (1 - baisse)},
        part_direct_b2b=direct,
    )
    for c in CANAUX:
        cmax = registre.groupe("m04.canaux")[c]["couverture_max"]
        assert 0.0 <= m4.couverture_suivante(registre, c, precedente * cmax, e) <= cmax
        assert 0.0 <= m4.couverture_stationnaire(registre, c, e) <= cmax
        assert m4.facteur_attrition(registre, c, e) >= 1.0


@pytest.mark.parametrize("canal", CANAUX)
def test_monotonies(registre, canal):
    def cov(**k):
        return m4.couverture_suivante(registre, canal, 0.4, entree(**k))

    if canal != "app":
        assert cov(etp_effectifs={canal: 20.0}) > cov(etp_effectifs={canal: 10.0})
        assert cov(pression_pub=20.0) > cov(pression_pub=5.0)
    else:
        assert cov(budget_app=400_000.0) > cov(budget_app=100_000.0)
    if canal != "grands_comptes":
        assert cov(pull={canal: 0.4}) > cov(pull={canal: 0.1})
    # Plus d'attrition (Z plus grand) : moins de couverture.
    if canal != "app":
        sans = {**entree().etp, canal: 0}
        assert m4.facteur_attrition(registre, canal, entree(etp=sans)) > m4.facteur_attrition(registre, canal, entree())
        assert cov(etp=sans) < cov()


def test_rendements_decroissants(registre):
    valeurs = [m4.couverture_suivante(registre, "grands_comptes", 0.3, entree(etp_effectifs={"grands_comptes": f})) for f in (0, 10, 20, 30, 40)]
    gains = [b - a for a, b in pairwise(valeurs)]
    assert all(g > 0 for g in gains) and gains == sorted(gains, reverse=True)


def test_compression_de_marge(registre):
    """Une baisse de prix de 25 % réduit la marge du partenaire et accélère le déréférencement."""
    avant = m4.marge_partenaire(registre, "integrateurs", 400.0)
    apres = m4.marge_partenaire(registre, "integrateurs", 300.0)
    e = entree(marge_avant={"integrateurs": avant}, marge={"integrateurs": apres})
    assert m4.facteur_attrition(registre, "integrateurs", e) == pytest.approx(
        m4.facteur_attrition(registre, "integrateurs", entree()) + registre.valeur("m04.acceleration_marge") * 0.25
    )
    assert m4.couverture_suivante(registre, "integrateurs", 0.5, e) < m4.couverture_suivante(registre, "integrateurs", 0.5, entree())


def test_conflit_de_canal(registre):
    seuil = registre.valeur("m04.seuil_conflit_direct")
    sous = m4.couverture_suivante(registre, "integrateurs", 0.5, entree(part_direct_b2b=seuil))
    dessus = m4.couverture_suivante(registre, "integrateurs", 0.5, entree(part_direct_b2b=seuil + 0.3))
    assert dessus < sous
    # Le conflit ne touche que les intégrateurs.
    assert m4.facteur_attrition(registre, "grands_comptes", entree(part_direct_b2b=0.9)) == m4.facteur_attrition(
        registre, "grands_comptes", entree()
    )


def test_programme_partenaires(registre):
    assert m4.couverture_suivante(registre, "integrateurs", 0.4, entree(partenaires=0.3)) > m4.couverture_suivante(
        registre, "integrateurs", 0.4, entree()
    )


# ----------------------------------------------------------------------------------------
# §4.1 Effectifs : mouvements, coûts, rampe
# ----------------------------------------------------------------------------------------
def test_reallocation_gratuite_et_mouvements_sur_l_effectif_total(registre):
    assert m4.mouvements({"grands_comptes": 10, "integrateurs": 10}, {"grands_comptes": 15, "integrateurs": 5}) == {"recrues": 0, "departs": 0}
    assert m4.cout_mouvements(registre, {"grands_comptes": 10, "integrateurs": 10}, {"grands_comptes": 15, "integrateurs": 5}, 1.0) == 0
    cout_etp = registre.valeur("m04.cout_etp")
    recrutement = m4.cout_mouvements(registre, {"grands_comptes": 10, "integrateurs": 0}, {"grands_comptes": 12, "integrateurs": 0}, 1.0)
    assert recrutement == multiplier(2 * en_centimes(cout_etp["grands_comptes"]), registre.valeur("m04.cout_recrutement"))
    depart = m4.cout_mouvements(registre, {"grands_comptes": 0, "integrateurs": 10}, {"grands_comptes": 0, "integrateurs": 7}, 1.0)
    assert depart == multiplier(3 * en_centimes(cout_etp["integrateurs"]), registre.valeur("m04.cout_licenciement"))


def test_rampe_de_productivite(registre, etat0):
    """À même effectif final, recruter 10 ETP d'un coup donne une couverture plus faible la première année."""
    assert m4.productivite(registre, {"grands_comptes": 20}, {"grands_comptes": 20}) == 1.0
    assert m4.productivite(registre, {"grands_comptes": 10}, {"grands_comptes": 20}) == pytest.approx(
        1 - (1 - registre.valeur("m04.productivite_recrue")) * 10 / 20
    )
    prec = etat0.sous_etat("distribution")
    formulaires = {f: d.formulaires for f, d in etat0.decisions_appliquees.items()}
    effectifs = {b: dict(v) for b, v in prec.effectifs.items()}
    effectifs[PRO]["grands_comptes"] -= 10
    recrutement = dataclasses.replace(prec, effectifs=figer(effectifs))

    def couverture(p):
        return m4.calculer(
            registre, formulaires, etat0.sous_etat("portefeuille"), etat0.sous_etat("demande").population,
            etat0.sous_etat("communication").pression, {"dialoq": 8.0, "codeq": 8.0}, p, {}, etat0.sous_etat("marche"),
        ).couverture[PRO]["grands_comptes"]

    assert couverture(recrutement) < couverture(prec)


def test_couts_de_recrutement_dans_les_engagements(scenario, registre):
    """La réallocation entre canaux ne coûte rien ; une hausse de l'effectif total coûte h · c^FTE par recrue."""
    def reallouer(d, t):
        fc = dict(d["F1"]["force_commerciale"][PRO])
        fc["etp_grands_comptes"], fc["etp_integrateurs"] = 16, 4
        d["F1"]["force_commerciale"][PRO] = fc

    etats = pipeline.simuler_partie(scenario, registre, 1, 1, _decisions(scenario, reallouer, 1))
    lignes = [l for l in etats[1].decisions_appliquees["F1"].engagements if l.categorie == "recrutement"]
    assert [l.montant for l in lignes] == [0]
    assert etats[1].sous_etat("distribution").mouvements["F1"] == {"recrues": 0, "departs": 0}


# ----------------------------------------------------------------------------------------
# Pipeline : rétention, élasticité, arbitrage des canaux
# ----------------------------------------------------------------------------------------
def test_retention_sans_commerciaux(scenario, registre):
    """Après l'arrêt total des commerciaux grands comptes, la couverture tombe sous 30 % de sa valeur en 2 périodes."""
    etats = pipeline.simuler_partie(scenario, registre, 1, 2, _decisions(scenario, _effectif("F1", PRO, gc=0), 2))
    cov = [e.sous_etat("distribution").couverture[PRO]["grands_comptes"] for e in etats]
    assert cov[2] < 0.3 * cov[0]
    assert _demande(etats[2], PRO) < _demande(etats[0], PRO)


def test_elasticite_force_de_vente(scenario, registre):
    """Effectif commercial des marques professionnelles accru de 25 % et maintenu : élasticité des ventes dans la
    fourchette publiée (0,2 à 0,4) après 4 périodes, plus faible la première année (stock de couverture, rampe)."""
    ref = pipeline.simuler_partie(scenario, registre, 1, 4, _decisions(scenario, lambda d, t: None, 4))
    an1, an4 = [], []
    for f, b in (("F1", "F1-D-02"), ("F2", "F2-D-02"), ("F3", "F3-D-02"), ("F4", "F4-D-02")):
        alt = pipeline.simuler_partie(scenario, registre, 1, 4, _decisions(scenario, _effectif(f, b, gc=15, integ=10), 4))
        an1.append(math.log(_demande(alt[1], b) / _demande(ref[1], b)) / math.log(1.25))
        an4.append(math.log(_demande(alt[4], b) / _demande(ref[4], b)) / math.log(1.25))
    lo, hi = registre.cibles["m04"]["elasticite_force_vente"]["plage"]
    assert lo <= sum(an4) / len(an4) <= hi
    assert all(0 < x < y for x, y in zip(an1, an4))


def test_arbitrage_des_canaux(scenario, registre, etat0):
    """Chaque canal a son économie : le prix net par siège diffère selon le canal, et une marque professionnelle
    privée de force de vente perd ses ventes en grands comptes et en intégrateurs sans les retrouver ailleurs."""
    pn = etat0.sous_etat("distribution").prix_nets[PRO]
    assert pn["direct"] > pn["grands_comptes"] > pn["integrateurs"] > pn["app"]
    etats = pipeline.simuler_partie(scenario, registre, 1, 3, _decisions(scenario, _effectif("F1", PRO, gc=0, integ=0), 3))
    ref = pipeline.simuler_partie(scenario, registre, 1, 3, _decisions(scenario, lambda d, t: None, 3))

    def par_canal(etat):
        sortie = {}
        for canaux in etat.sous_etat("marche").ventes[PRO].values():
            for c, q in canaux.items():
                sortie[c] = sortie.get(c, 0.0) + q
        return sortie

    sans, avec = par_canal(etats[3]), par_canal(ref[3])
    assert sans["grands_comptes"] < 0.5 * avec["grands_comptes"]
    assert sans["integrateurs"] < 0.5 * avec["integrateurs"]
    assert sum(sans.values()) < sum(avec.values())
