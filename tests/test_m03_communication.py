"""M03 : communication et notoriété (fiche M03 §8, critères d'acceptation de l'incrément E3)."""

import copy
import dataclasses
import math
from itertools import pairwise
from pathlib import Path

import pytest
import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

from acastrat.engine import pipeline
from acastrat.engine import scenario as module_scenario
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m03_communication as m3

SCENARIO_TEST = Path(__file__).resolve().parents[1] / "scenarios" / "test-minimal.yaml"
MARQUE = "F1-D-01"
PRO = "F1-D-02"


@pytest.fixture(scope="module")
def etat0(scenario, registre):
    return pipeline.etat_initial(scenario, registre, Graines(1))


def plans_de(registre, etat):
    formulaires = [d.formulaires for _f, d in sorted(etat.decisions_appliquees.items())]
    return m3.plans_depuis_formulaires(
        registre, formulaires, etat.sous_etat("portefeuille"), etat.sous_etat("demande").population, 1.0
    )


def marques(etat):
    return sorted(m.id for m in etat.sous_etat("portefeuille").actives())


def annee(registre, etat0, plans, prec=None, notoriete=None, plancher=None, adstock=None):
    """Une période de M03 sur Dialoq (pas de congestion digitale : dépense précédente nulle)."""
    prec = prec or etat0.sous_etat("communication")
    return m3.calculer_marche(
        registre, "dialoq", marques(etat0), plans, etat0.sous_etat("demande").population, 1.0, 0.0,
        prec.adstock if adstock is None else adstock,
        prec.notoriete if notoriete is None else notoriete,
        plancher or {},
    )


def sans_actif(etat0):
    return {b: {} for b in marques(etat0)}


def gain(registre, etat0, plans, marque, segment, a0=0.2, adstock=None):
    """Gain de notoriété de `marque` sur `segment` en une période (hors oubli), départ a0 partout."""
    notoriete = {b: {s: a0 for s in etat0.sous_etat("communication").notoriete[b]} for b in marques(etat0)}
    r = annee(registre, etat0, plans, notoriete=notoriete, adstock=sans_actif(etat0) if adstock is None else adstock)
    f = registre.valeur("m03.oubli")[segment]
    return r["notoriete"][marque][segment] - a0 * (1 - f)


def avec(plan, **changements):
    return dataclasses.replace(plan, **changements)


# ----------------------------------------------------------------------------------------
# Période 0
# ----------------------------------------------------------------------------------------
def test_periode_0(etat0, scenario):
    com = etat0.sous_etat("communication")
    assert com.notoriete == {m.id: dict(m.notoriete) for m in scenario.marques}
    assert all(0.0 < v < 1.0 for d in com.activation.values() for v in d.values())
    assert com.depense_digitale["dialoq"] > 0
    assert all(v > 0 for v in com.media_effectif.values())
    # Adstock stationnaire : S = g / (1 − λ) pour les contenus (λ = 0,6).
    s = com.adstock[MARQUE]["etudiants"]
    assert s["contenus"] > 0 and s["evenements"] == 0.0


def test_efficacite_recherche(registre):
    assert m3.efficacite_recherche(registre, 0.0) == 1.0
    valeurs = [m3.efficacite_recherche(registre, rs) for rs in (0.0, 0.04, 0.08, 0.15, 0.5)]
    assert valeurs == sorted(valeurs) and valeurs[-1] <= 1.0 + registre.valeur("m03.alpha_recherche")


def test_congestion_digitale(registre):
    libre = m3.couts_par_mille(registre, "dialoq", 1.0, 0.0)
    encombre = m3.couts_par_mille(registre, "dialoq", 1.0, registre.valeur("m03.depense_digitale_ref")["dialoq"])
    assert encombre["digital_payant"] == pytest.approx(libre["digital_payant"] * (1 + registre.valeur("m03.eta_congestion")))
    assert encombre["traditionnels"] == libre["traditionnels"]
    assert m3.couts_par_mille(registre, "dialoq", 1.1, 0.0)["contenus"] == pytest.approx(1.1 * libre["contenus"])


# ----------------------------------------------------------------------------------------
# §8 Bornes, oubli, saturation, part de voix
# ----------------------------------------------------------------------------------------
@settings(max_examples=40, deadline=None)
@given(
    budget=st.floats(0.0, 50_000_000.0),
    rs=st.floats(0.0, 0.5),
    direct=st.floats(0.0, 10_000_000.0),
    plancher=st.floats(0.0, 1.0),
    a0=st.floats(0.0, 1.0),
)
def test_bornes(registre, etat0, budget, rs, direct, plancher, a0):
    plans = plans_de(registre, etat0)
    plans[MARQUE] = avec(plans[MARQUE], budget_media=budget, part_recherche=rs, budget_direct=direct)
    notoriete = {b: {s: a0 for s in v} for b, v in etat0.sous_etat("communication").notoriete.items()}
    planchers = {MARQUE: {s: plancher for s in notoriete[MARQUE]}}
    r = annee(registre, etat0, plans, notoriete=notoriete, plancher=planchers)
    for b in marques(etat0):
        for s, a in r["notoriete"][b].items():
            assert planchers.get(b, {}).get(s, 0.0) <= a <= 1.0
            assert 0.0 <= r["activation"][b][s] <= 1.0
            assert all(v >= 0.0 for v in r["adstock"][b][s].values())
        assert r["pression"][b] >= 0.0


def test_oubli_geometrique_jusqu_au_plancher(registre, etat0):
    plans = plans_de(registre, etat0)
    plans[MARQUE] = avec(plans[MARQUE], budget_media=0.0, budget_direct=0.0)
    notoriete = {b: dict(v) for b, v in etat0.sous_etat("communication").notoriete.items()}
    adstock = {b: dict(v) for b, v in etat0.sous_etat("communication").adstock.items()}
    adstock[MARQUE] = {}
    f = registre.valeur("m03.oubli")["grand_public"]
    plancher = {MARQUE: {"grand_public": 0.1}}
    a = notoriete[MARQUE]["grand_public"]
    for _ in range(12):
        r = annee(registre, etat0, plans, notoriete=notoriete, adstock=adstock, plancher=plancher)
        attendu = max(a * (1 - f), 0.1)
        assert r["notoriete"][MARQUE]["grand_public"] == pytest.approx(attendu)
        a = attendu
        notoriete = {b: dict(v) for b, v in r["notoriete"].items()}
        adstock = r["adstock"]
    assert a == pytest.approx(0.1)


def test_rendements_decroissants(registre, etat0):
    """Le gain marginal de notoriété par euro décroît avec le budget."""
    plans = plans_de(registre, etat0)
    gains = []
    for budget in (0.0, 2e6, 4e6, 6e6, 8e6, 10e6):
        p = dict(plans)
        p[MARQUE] = avec(plans[MARQUE], budget_media=budget)
        gains.append(gain(registre, etat0, p, MARQUE, "grand_public"))
    marginaux = [b - a for a, b in pairwise(gains)]
    assert all(m > 0 for m in marginaux)
    assert marginaux == sorted(marginaux, reverse=True)


def test_part_de_voix(registre, etat0):
    """À budget égal, le gain de notoriété diminue quand les concurrents communiquent davantage."""
    plans = plans_de(registre, etat0)
    gains = []
    for facteur in (0.0, 1.0, 2.0):
        p = {b: (pl if b == MARQUE else avec(pl, budget_media=pl.budget_media * facteur)) for b, pl in plans.items()}
        gains.append(gain(registre, etat0, p, MARQUE, "grand_public"))
    assert gains[0] > gains[1] > gains[2] > 0


def test_habitudes_medias(registre, etat0):
    """Sur les Grands comptes, un mix aligné sur leurs habitudes (événements, relations presse) bat un mix mal
    aligné (médias traditionnels, digital payant) d'au moins 30 %, à budget égal."""
    plans = plans_de(registre, etat0)
    base = avec(plans[PRO], segments={"grands_comptes": 1.0}, part_recherche=0.0)
    aligne = dict(plans, **{PRO: avec(base, medias={"evenements": 0.5, "rp_influence": 0.5})})
    mal = dict(plans, **{PRO: avec(base, medias={"traditionnels": 0.5, "digital_payant": 0.5})})
    assert gain(registre, etat0, aligne, PRO, "grands_comptes") >= 1.3 * gain(registre, etat0, mal, PRO, "grands_comptes")


@pytest.mark.parametrize("categorie, periodes_actives", [("contenus", 3), ("digital_payant", 1)])
def test_persistance_des_actifs(registre, etat0, categorie, periodes_actives):
    """Un euro de contenus agit sur au moins 3 périodes ; un euro de digital payant, sur la seule période."""
    plans = plans_de(registre, etat0)
    impulsion = dict(plans, **{MARQUE: avec(plans[MARQUE], medias={categorie: 1.0})})
    arret = dict(plans, **{MARQUE: avec(plans[MARQUE], budget_media=0.0)})
    adstock = sans_actif(etat0)
    stocks = []
    for t in range(4):
        r = annee(registre, etat0, impulsion if t == 0 else arret, adstock=adstock)
        stocks.append(r["adstock"][MARQUE]["etudiants"][categorie])
        adstock = r["adstock"]
    assert all(s > 0 for s in stocks[:periodes_actives])
    if periodes_actives == 1:
        assert stocks[1:] == [0.0, 0.0, 0.0]
    else:
        assert stocks[2] == pytest.approx(stocks[0] * registre.groupe("m03.medias")[categorie]["adstock"] ** 2)


def test_activation_sans_persistance(registre, etat0):
    plans = plans_de(registre, etat0)
    r = annee(registre, etat0, plans)
    sans = dict(plans, **{MARQUE: avec(plans[MARQUE], budget_media=0.0, budget_direct=0.0)})
    r2 = annee(registre, etat0, sans, prec=dataclasses.replace(etat0.sous_etat("communication")))
    assert r["activation"][MARQUE]["grand_public"] > 0
    assert r2["activation"][MARQUE]["grand_public"] == 0.0


def test_initiatives_education_et_grand_evenement(registre, etat0):
    plans = plans_de(registre, etat0)
    pop = etat0.sous_etat("demande").population
    segments = list(etat0.sous_etat("communication").notoriete[MARQUE])
    for initiative, segment in (("education", "etudiants"), ("grand_evenement", "grands_comptes")):
        eq = m3.equivalents_initiatives(registre, [initiative], segments, pop, 1.0)
        p = dict(plans, **{MARQUE: avec(plans[MARQUE], equivalents=eq)})
        assert gain(registre, etat0, p, MARQUE, segment) > gain(registre, etat0, plans, MARQUE, segment)


# ----------------------------------------------------------------------------------------
# Pipeline : notoriété, élasticité publicitaire, marque mal positionnée
# ----------------------------------------------------------------------------------------
def _decisions(scenario, modifier, periodes, nb=3):
    decisions = {}
    for t in range(1, nb + 1):
        d = {f: copy.deepcopy(dict(scenario.decisions_initiales[f])) for f in scenario.ids_entreprises()}
        if t in periodes:
            modifier(d)
        decisions[t] = d
    return decisions


def _budget(entreprise, marque, facteur):
    def modifier(d):
        pub = d[entreprise]["mix"][marque]["pub"]
        d[entreprise]["mix"][marque]["pub"] = {**pub, "budget": pub["budget"] * facteur}
    return modifier


def _demande(etat, marque):
    return sum(x for d in etat.sous_etat("marche").demande[marque].values() for x in d.values())


def test_elasticite_publicitaire(scenario, registre):
    """+10 % de budget publicitaire en période 1 : élasticité de court terme moyenne dans [0,05 ; 0,2] ;
    effet cumulé sur 3 périodes nettement supérieur (« environ le double », Sethuraman et al. 2011)."""
    ref = pipeline.simuler_partie(scenario, registre, 1, 3, _decisions(scenario, lambda d: None, set()))
    court, long = [], []
    for f, b in (("F1", "F1-D-01"), ("F2", "F2-D-02"), ("F3", "F3-D-01"), ("F4", "F4-D-02")):
        alt = pipeline.simuler_partie(scenario, registre, 1, 3, _decisions(scenario, _budget(f, b, 1.1), {1}))
        base = _demande(ref[1], b)
        court.append((_demande(alt[1], b) / base - 1) / 0.1)
        long.append(sum(_demande(alt[t], b) - _demande(ref[t], b) for t in (1, 2, 3)) / base / 0.1)
    moyenne = sum(court) / len(court)
    assert 0.05 <= moyenne <= 0.2
    assert all(c > 0 for c in court)
    assert 1.5 <= (sum(long) / len(long)) / moyenne <= 4.0


def test_notoriete_monte_sature_puis_s_oublie(registre_base):
    """Une marque inconnue qui communique gagne de la notoriété avec des gains décroissants ; à l'arrêt de la
    campagne, la notoriété s'érode vers le plancher de ses clients."""
    brut = yaml.safe_load(SCENARIO_TEST.read_text(encoding="utf-8"))
    for m in brut["marques"]:
        if m["id"] == MARQUE:
            m["notoriete"] = 0.0
    sc = module_scenario.depuis_dict(brut, registre_base)
    reg = sc.registre(registre_base)
    decisions = _decisions(sc, _budget("F1", MARQUE, 0.0), {6, 7, 8, 9}, nb=9)
    etats = pipeline.simuler_partie(sc, reg, 1, 9, decisions)
    a = [e.sous_etat("communication").notoriete[MARQUE]["grand_public"] for e in etats]
    gains = [y - x for x, y in pairwise(a[:6])]
    assert a[0] == 0.0 and all(g > 0 for g in gains)
    assert gains == sorted(gains, reverse=True)
    assert all(y < x for x, y in pairwise(a[5:]))


def test_marque_mal_positionnee_ne_gagne_pas_avec_un_gros_budget(registre_base):
    """Une marque très éloignée des idéaux, avec un budget publicitaire triplé et une campagne de repositionnement,
    vend davantage, mais reste très loin derrière les marques bien positionnées au budget ordinaire."""
    brut = yaml.safe_load(SCENARIO_TEST.read_text(encoding="utf-8"))
    for m in brut["marques"]:
        if m["id"] == "F4-D-01":
            m["attributs"] = {"raisonnement": 2, "ton": 3, "prudence": 7, "memoire": 12, "securite": 2}
    sc = module_scenario.depuis_dict(brut, registre_base)
    reg = sc.registre(registre_base)

    def gros_budget(d):
        mix = d["F4"]["mix"]["F4-D-01"]
        mix["pub"] = {**mix["pub"], "budget": mix["pub"]["budget"] * 3, "part_recherche": 0.15}
        mix["objectifs_perceptuels"] = [{"dimension": "ton", "cible": 5.5}]

    ordinaire = pipeline.simuler_partie(sc, reg, 1, 4, _decisions(sc, lambda d: None, set(), nb=4))
    etats = pipeline.simuler_partie(sc, reg, 1, 4, _decisions(sc, gros_budget, {1, 2, 3, 4}, nb=4))
    assert _demande(etats[-1], "F4-D-01") > 2 * _demande(ordinaire[-1], "F4-D-01")  # la publicité agit…
    for e in etats[1:]:
        bien = max(_demande(e, b) for b in ("F1-D-01", "F2-D-01", "F3-D-01"))
        assert _demande(e, "F4-D-01") < 0.1 * bien  # …mais ne compense pas un mauvais produit
    # La perception a bougé, dans la borne de crédibilité.
    p = etats[-1].sous_etat("perceptions")
    assert 0 < p.perceptions["F4-D-01"]["ton"] - p.ancres["F4-D-01"]["ton"] <= reg.valeur("m02.delta_max_interieur")


def test_pression_transmise(etat0):
    com = etat0.sous_etat("communication")
    assert com.pression[MARQUE] > 0
    assert set(com.pression) == set(com.media_effectif)
    assert math.isfinite(sum(com.pression.values()))
