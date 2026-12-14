"""M07 : capacité, parc GPU et coûts de service (fiche M07 §8, critères d'acceptation de l'incrément E5)."""

import copy
import dataclasses
import math
from itertools import pairwise

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from acastrat.engine import grand_livre as gl
from acastrat.engine import pipeline
from acastrat.engine.erreurs import ErreurDecision
from acastrat.engine.etat import figer
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m07_capacite as m7
from acastrat.engine.modules.m08_finance import prix_plancher
from acastrat.engine.modules.m10_environnement import prix_calcul

GP = "F1-D-01"
PRO = "F1-D-02"


@pytest.fixture(scope="module")
def etat0(scenario, registre):
    return pipeline.etat_initial(scenario, registre, Graines(1))


@pytest.fixture(scope="module")
def reference(scenario, registre):
    return pipeline.simuler_partie(scenario, registre, 1, 4)


def _decisions(scenario, modifier, nb):
    decisions = {}
    for t in range(1, nb + 1):
        d = {f: copy.deepcopy(dict(scenario.decisions_initiales[f])) for f in scenario.ids_entreprises()}
        modifier(d, t)
        decisions[t] = d
    return decisions


def _plan(marque, plan, depuis=1):
    def modifier(d, t):
        if t >= depuis:
            d[marque[:2]]["mix"][marque]["plan_capacite"] = plan
    return modifier


def _ventes(etat, marque):
    return sum(sum(c.values()) for c in etat.sous_etat("marche").ventes[marque].values())


# ----------------------------------------------------------------------------------------
# Courbe d'expérience (§4.1)
# ----------------------------------------------------------------------------------------
def test_doubler_le_cumul_reduit_l_intensite_de_20_pourcent(registre):
    a = m7.intensite(registre, 100.0, 400_000.0, 0.0)
    b = m7.intensite(registre, 100.0, 800_000.0, 0.0)
    assert b / a == pytest.approx(0.8)


def test_premiers_sieges_plus_couteux_que_l_intensite_de_base(registre):
    # 100 000 sièges sans historique : cumul à mi-période 50 000 < volume de référence
    assert m7.intensite(registre, 100.0, 0.0, 100_000.0) == pytest.approx(100.0 / 0.8)
    # le cumul de démarrage borne le coût des tout premiers sièges
    assert m7.intensite(registre, 100.0, 0.0, 1_000.0) == pytest.approx(100.0 * (0.25 ** math.log2(0.8)))


def test_plancher_d_optimisation(registre):
    assert m7.intensite(registre, 100.0, 1e15, 0.0) == pytest.approx(40.0)


def test_l_experience_s_accumule_avec_les_sieges_servis(reference):
    for b in (GP, PRO):
        for e_prec, e in pairwise(reference):
            cap = e.sous_etat("capacite")
            assert cap.cumul[b] == pytest.approx(e_prec.sous_etat("capacite").cumul[b] + cap.sieges_servis[b])
        intensites = [e.sous_etat("capacite").intensite[b] for e in reference[1:]]
        assert intensites == sorted(intensites, reverse=True)


# ----------------------------------------------------------------------------------------
# Allocation, facturation cloud (§4.3)
# ----------------------------------------------------------------------------------------
@settings(max_examples=200, deadline=None)
@given(
    st.floats(0, 1e9),
    st.dictionaries(st.sampled_from(["a", "b", "c"]), st.floats(0, 1e9), min_size=1),
    st.permutations(["a", "b", "c"]),
    st.integers(0, 3),
)
def test_allocation_conservative(capacite, besoins, ordre, n):
    priorite = ordre[:n]
    own = m7.allouer(capacite, besoins, priorite)
    assert set(own) == set(besoins)
    assert sum(own.values()) <= capacite * (1 + 1e-12) + 1e-6
    for b, v in own.items():
        assert -1e-9 <= v <= besoins[b] * (1 + 1e-12)
    # la marque prioritaire est servie la première
    if priorite and priorite[0] in besoins:
        assert own[priorite[0]] == pytest.approx(min(besoins[priorite[0]], capacite))


@settings(max_examples=200, deadline=None)
@given(st.floats(0, 1e9), st.floats(0, 1e9), st.floats(0, 1e9))
def test_facture_cloud_engagement_continuite_et_croissance(registre, reservation, u1, u2):
    c = 0.5
    f1, f2 = (m7.facture_cloud(registre, c, reservation, u) for u in sorted((u1, u2)))
    assert f1 >= 0.8 * reservation * c * (1 - 1e-12)
    assert f2 >= f1 * (1 - 1e-12)
    # continuité au point de réservation, prime de 40 % au-delà
    assert m7.facture_cloud(registre, c, reservation, reservation) == pytest.approx(reservation * c)
    assert m7.facture_cloud(registre, c, reservation, reservation + 1000) == pytest.approx(reservation * c + 1000 * c * 1.4)
    d = m7.detail_cloud(registre, c, reservation, u1)
    assert sum(d.values()) == pytest.approx(m7.facture_cloud(registre, c, reservation, u1))


def test_conservation_du_calcul(reference, registre):
    for e in reference[1:]:
        cap = e.sous_etat("capacite")
        for b, s in cap.sieges_servis.items():
            assert s == pytest.approx(_ventes(e, b))
            assert s <= cap.plafond[b] * (1 + 1e-9)
        for f, u in cap.utilisation_parc.items():
            assert 0.0 <= u <= 1.0 + 1e-12
            dispo = m7.capacite_disponible(registre, cap.parc[f], e.periode)
            alloue = sum(cap.allocation[b] for b in cap.allocation if b.startswith(f))
            assert alloue <= dispo * (1 + 1e-12)


# ----------------------------------------------------------------------------------------
# Comptabilité du parc (§4.2)
# ----------------------------------------------------------------------------------------
def test_amortissements_et_valeur_nette(registre):
    l = m7.lot(registre, 1, 1_234_567.0)
    assert sum(m7.annuites(registre, l)) == l["valeur"] > 0
    vnc = [m7.valeur_nette_debut(registre, l, t) for t in (2, 3, 4)]
    assert vnc[0] == l["valeur"] and vnc == sorted(vnc, reverse=True) and min(vnc) > 0
    assert [m7.disponible(registre, l, t) for t in range(1, 6)] == [False, True, True, True, False]


def test_parc_amorti_au_centime_et_grand_livre_equilibre(scenario, registre, reference):
    lots = reference[0].sous_etat("capacite").parc["F1"]
    valeur = sum(l["valeur"] for l in lots)
    ecritures = [e for etat in reference[1:] for e in etat.ecritures]
    gl.verifier_equilibre(ecritures)
    amortis = sum(e.montant for e in ecritures if e.entreprise == "F1" and e.credit == gl.PARC)
    assert amortis == valeur  # parc initial acheté en période 0 : amorti en périodes 1 à 3
    # charge de capital sur la valeur nette de début de période
    r = registre.valeur("m10.cout_capital_groupe")
    for e in reference[1:4]:
        cap = e.sous_etat("capacite")
        attendu = sum(round(m7.valeur_nette_debut(registre, l, e.periode) * r) for l in lots)
        opex = sum(round(0.3 * l["opex"] * l["capacite"] * 100) for l in lots)
        fixe = sum(cap.couts[b]["parc_autres"] for b in (GP, PRO)) + cap.inutilise["F1"]["autres"]
        variable = fixe - attendu - opex
        assert variable >= 0  # exploitation variable, au prorata de l'usage
    # période 4 : plus de parc, tout le calcul vient du cloud
    cap4 = reference[4].sous_etat("capacite")
    assert cap4.utilisation_parc["F1"] == 0.0
    assert cap4.couts[GP]["parc_amortissement"] == cap4.couts[GP]["parc_autres"] == 0


def test_investissement_inscrit_a_l_actif(scenario, registre):
    def achat(d, t):
        if t == 1:
            d["F1"]["capacite"] = {"achat_parc_uc": 5_000_000.0}

    etats = pipeline.simuler_partie(scenario, registre, 1, 2, _decisions(scenario, achat, 2))
    valeur = round(5_000_000.0 * prix_calcul(registre, 1)["parc"] * 100)
    assert etats[1].sous_etat("capacite").investissement["F1"] == valeur
    achats = [e for e in etats[1].ecritures if e.debit == gl.PARC]
    assert [(e.entreprise, e.credit, e.montant) for e in achats] == [("F1", gl.GROUPE, valeur)]
    # l'investissement ne pèse pas sur la contribution de la période d'achat
    base = pipeline.simuler_partie(scenario, registre, 1, 1)
    assert etats[1].sous_etat("finance").contribution_nette["F1"] == base[1].sous_etat("finance").contribution_nette["F1"]
    # le lot livré en période 2 augmente le parc disponible
    p2 = etats[2].sous_etat("capacite").parc["F1"]
    assert m7.capacite_disponible(registre, p2, 2) == pytest.approx(30_000_000 + 5_000_000)


def test_plafond_d_investissement(scenario, registre):
    def achat(d, t):
        d["F1"]["capacite"] = {"achat_parc_uc": 1e10}

    with pytest.raises(ErreurDecision, match="plafond"):
        pipeline.simuler_partie(scenario, registre, 1, 1, _decisions(scenario, achat, 1))


# ----------------------------------------------------------------------------------------
# Arbitrage parc propre contre cloud (§4.4)
# ----------------------------------------------------------------------------------------
def seuil_de_rentabilite(registre, periode_achat):
    """Utilisation u* du parc sur sa vie qui égale le coût du même calcul au cloud réservé."""
    l = m7.lot(registre, periode_achat, 1.0e6)
    r = registre.valeur("m10.cout_capital_groupe")
    o = registre.valeur("m07.part_fixe_opex")
    vie = [t for t in range(periode_achat + 1, periode_achat + 4)]
    fixe = sum(m7.annuites(registre, l)) / 100 + sum(r * m7.valeur_nette_debut(registre, l, t) / 100 for t in vie)
    fixe += len(vie) * o * l["opex"] * l["capacite"]
    marge_par_uc = sum(prix_calcul(registre, t)["cloud"] - (1 - o) * l["opex"] for t in vie)
    return fixe / (l["capacite"] * marge_par_uc)


def test_seuil_de_rentabilite_du_parc_non_trivial(registre):
    u = seuil_de_rentabilite(registre, 1)
    assert 0.65 <= u <= 0.72  # fiche M07 §4.4 : 65 à 70 %


def test_obsolescence_d_un_parc_achete_avant_une_generation(registre):
    # génération de GPU en période 5 (−35 %) : un parc acheté en 4 ne se rentabilise pas
    assert seuil_de_rentabilite(registre, 4) > 1.0
    assert seuil_de_rentabilite(registre, 5) < 0.9
    assert prix_calcul(registre, 5)["cloud"] == pytest.approx(prix_calcul(registre, 4)["cloud"] * 0.93 * 0.65)


# ----------------------------------------------------------------------------------------
# Critères d'acceptation de l'incrément E5
# ----------------------------------------------------------------------------------------
def test_pas_de_stock_reporte(scenario, registre, reference):
    # un plan très supérieur aux ventes en période 1 n'augmente pas ce qui peut être servi en période 2
    etats = pipeline.simuler_partie(scenario, registre, 1, 2, _decisions(scenario, lambda d, t: t == 1 and _plan(GP, 3_000_000)(d, t), 2))
    assert etats[2].sous_etat("capacite").plafond[GP] == reference[2].sous_etat("capacite").plafond[GP]
    assert etats[2].sous_etat("capacite").plafond[GP] == pytest.approx(1.2 * scenario.decisions_initiales["F1"]["mix"][GP]["plan_capacite"])


def test_surcapacite_couteuse(scenario, registre, reference):
    etats = pipeline.simuler_partie(scenario, registre, 1, 1, _decisions(scenario, _plan(GP, 1_500_000), 1))
    ref, sur = reference[1], etats[1]
    assert _ventes(sur, GP) == pytest.approx(_ventes(ref, GP), rel=1e-9)  # la demande ne dépend pas du plan
    c_ref, c_sur = ref.sous_etat("capacite").couts[GP], sur.sous_etat("capacite").couts[GP]
    assert c_sur["cloud_engagement"] > c_ref["cloud_engagement"]
    cn = lambda e: e.sous_etat("finance").contribution_nette["F1"]
    assert cn(sur) < cn(ref)


def test_sous_capacite_ventes_perdues(scenario, registre, reference):
    plan = 100_000
    etats = pipeline.simuler_partie(scenario, registre, 1, 1, _decisions(scenario, _plan(GP, plan), 1))
    e = etats[1]
    assert e.sous_etat("capacite").sieges_servis[GP] == pytest.approx(1.2 * plan)
    assert e.sous_etat("marche").ventes_perdues[GP] > 0
    assert _ventes(e, GP) < _ventes(reference[1], GP)


def test_cout_unitaire_estime_ne_diverge_pas_avec_peu_de_ventes(registre, reference):
    for e in reference[1:]:
        cap = e.sous_etat("capacite")
        for b, est in cap.cout_unitaire_estime.items():
            marque = next(m for m in e.sous_etat("portefeuille").marques if m.id == b)
            theorique = m7.estimation_theorique(registre, marque, cap.intensite[b],
                                                e.sous_etat("env").prix_calcul_suivant["cloud"], e.sous_etat("env").ipc_suivant)
            assert 0 < est <= 1.5 * theorique


# ----------------------------------------------------------------------------------------
# Anti-dumping (M04 §4.5, M07 §4.5)
# ----------------------------------------------------------------------------------------
def _avec_cout_estime(etat, marque, cout):
    cap = etat.sous_etat("capacite")
    estime = dict(cap.cout_unitaire_estime, **{marque: cout})
    sous_etats = dict(etat.sous_etats, capacite=dataclasses.replace(cap, cout_unitaire_estime=figer(estime)))
    return dataclasses.replace(etat, sous_etats=figer(sous_etats))


def test_prix_sous_le_cout_refuse(scenario, registre, etat0):
    prec = _avec_cout_estime(etat0, GP, 150.0)
    plancher = prix_plancher(registre, GP, prec)
    assert plancher > 150.0
    d = copy.deepcopy(dict(scenario.decisions_initiales["F1"]))
    d["mix"][GP]["prix"] = 0.95 * plancher
    with pytest.raises(ErreurDecision, match="coût de revient"):
        pipeline.simuler_periode(prec, {"F1": d}, scenario, registre, Graines(1))
    d["mix"][GP]["prix"] = plancher * 1.01
    pipeline.simuler_periode(prec, {"F1": d}, scenario, registre, Graines(1))


def test_prix_par_defaut_releve_au_plancher(scenario, registre, etat0):
    prec = _avec_cout_estime(etat0, GP, 150.0)
    plancher = prix_plancher(registre, GP, prec)
    e1 = pipeline.simuler_periode(prec, {}, scenario, registre, Graines(1))
    assert e1.decisions_appliquees["F1"].formulaires["mix"][GP]["prix"] == pytest.approx(plancher)
    assert [x["motif"] for x in e1.validations["F1"].ecretages] == ["anti_dumping"]
