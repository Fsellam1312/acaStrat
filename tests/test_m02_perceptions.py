"""M02 : perceptions et positionnement (fiche M02 §8, critères d'acceptation de l'incrément E3)."""

import dataclasses

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from acastrat.engine import pipeline
from acastrat.engine.etat import EtatPortefeuille, figer
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m02_perceptions as m2

MARQUE = "F1-D-01"
PRO = "F1-D-02"


@pytest.fixture(scope="module")
def etat0(scenario, registre):
    return pipeline.etat_initial(scenario, registre, Graines(1))


def _formulaires(etat):
    return [d.formulaires for _f, d in sorted(etat.decisions_appliquees.items())]


def campagnes_de(etat):
    return {b: m2.campagne_depuis_mix(mix) for f in _formulaires(etat) for b, mix in f["mix"].items()}


def prix_de(etat):
    return {b: mix["prix"] for f in _formulaires(etat) for b, mix in f["mix"].items()}


def egaliser(campagnes, budget=2_000_000.0):
    """Toutes les marques dépensent la même somme en média, sans objectif."""
    return {b: dataclasses.replace(c, budget_media=budget, objectifs=[]) for b, c in campagnes.items()}


def annee(registre, etat0, prec=None, campagnes=None, notoriete=None, portefeuille=None, certifiees=frozenset()):
    """Une période de M02 à partir des données de la période 0."""
    port = portefeuille or etat0.sous_etat("portefeuille")
    if notoriete is None:
        notoriete = etat0.sous_etat("communication").notoriete
    return m2.calculer_perceptions(
        registre,
        etat0.sous_etat("env"),
        etat0.sous_etat("demande").population,
        port,
        prec if prec is not None else etat0.sous_etat("perceptions"),
        notoriete,
        campagnes or egaliser(campagnes_de(etat0)),
        prix_de(etat0),
        certifiees,
    )


def notoriete_uniforme(etat0, valeur):
    return {b: {s: valeur for s in v} for b, v in etat0.sous_etat("communication").notoriete.items()}


def avec_attributs(etat0, marque, **attributs):
    port = etat0.sous_etat("portefeuille")
    marques = tuple(
        dataclasses.replace(m, attributs=figer({**m.attributs, **attributs})) if m.id == marque else m for m in port.marques
    )
    return EtatPortefeuille(marques=marques)


def decale(etat, marque, attribut, base=0.0, delta=0.0):
    """Copie de l'état avec un écart B − o et un décalage Δ imposés sur un attribut."""
    b = {m: dict(v) for m, v in etat.base.items()}
    d = {m: dict(v) for m, v in etat.decalage.items()}
    b[marque][attribut] = etat.ancres[marque][attribut] + base
    d[marque][attribut] = delta
    return dataclasses.replace(etat, base=figer(b), decalage=figer(d))


# ----------------------------------------------------------------------------------------
# Période 0
# ----------------------------------------------------------------------------------------
def test_periode_0_perception_egale_realite(etat0):
    p = etat0.sous_etat("perceptions")
    assert p.perceptions == p.ancres == p.base
    assert all(v == 0.0 for d in p.decalage.values() for v in d.values())
    assert all(g == 0.0 for g in p.ecart_promesse.values())
    assert all(-10 <= v <= 10 for d in p.axes.values() for v in d.values())


def test_f_k_formes(registre):
    assert m2.f_k(registre, "dialoq", "ton", 1) == pytest.approx(1.0)
    assert m2.f_k(registre, "dialoq", "ton", 10) == pytest.approx(7.0)
    assert m2.f_k(registre, "dialoq", "memoire", 1000) == pytest.approx(7.0)
    # Rendements perceptuels décroissants sur la mémoire (logarithmique).
    gain_bas = m2.f_k(registre, "dialoq", "memoire", 16) - m2.f_k(registre, "dialoq", "memoire", 8)
    gain_haut = m2.f_k(registre, "dialoq", "memoire", 1000) - m2.f_k(registre, "dialoq", "memoire", 500)
    assert gain_bas == pytest.approx(gain_haut)  # doubler vaut toujours la même chose…
    assert m2.f_k(registre, "dialoq", "memoire", 508) - m2.f_k(registre, "dialoq", "memoire", 8) > 6 * (
        m2.f_k(registre, "dialoq", "memoire", 1000) - m2.f_k(registre, "dialoq", "memoire", 508)
    )  # …donc ajouter 500 k tokens vaut beaucoup moins en haut de l'échelle


# ----------------------------------------------------------------------------------------
# §8 Neutralité, bornes
# ----------------------------------------------------------------------------------------
def test_neutralite_sans_publicite(registre, etat0):
    u0, r = registre.valeur("m02.u0_apprentissage"), registre.valeur("m02.r_retour")
    prec = decale(etat0.sous_etat("perceptions"), MARQUE, "ton", base=0.8, delta=0.5)
    sans_pub = egaliser(campagnes_de(etat0), budget=0.0)
    etat = prec
    for t in range(1, 6):
        etat = annee(registre, etat0, prec=etat, campagnes=sans_pub)
        o = etat.ancres[MARQUE]["ton"]
        assert etat.base[MARQUE]["ton"] - o == pytest.approx(0.8 * (1 - u0) ** t)
        assert etat.decalage[MARQUE]["ton"] == pytest.approx(0.5 * (1 - r) ** t)


@settings(max_examples=40, deadline=None)
@given(
    budget=st.floats(0.0, 50_000_000.0),
    rs=st.floats(0.0, 0.5),
    cible=st.floats(1.0, 7.0),
    cible_axe=st.floats(-10.0, 10.0),
    notoriete=st.floats(0.0, 1.0),
)
def test_bornes(registre, etat0, budget, rs, cible, cible_axe, notoriete):
    campagnes = egaliser(campagnes_de(etat0))
    campagnes[MARQUE] = dataclasses.replace(
        campagnes[MARQUE],
        budget_media=budget,
        part_recherche=rs,
        objectifs=[{"dimension": "securite", "cible": cible}, {"dimension": "puissance", "cible": cible_axe}],
    )
    etat = etat0.sous_etat("perceptions")
    for _ in range(4):
        etat = annee(registre, etat0, prec=etat, campagnes=campagnes, notoriete=notoriete_uniforme(etat0, notoriete))
        for b, d in etat.decalage.items():
            for k, v in d.items():
                borne = registre.valeur("m02.delta_max_monotone" if k in ("memoire", "securite") else "m02.delta_max_interieur")
                assert abs(v) <= borne + 1e-12
                assert 1.0 <= etat.perceptions[b][k] <= 7.0
            assert etat.ecart_promesse[b] >= 0.0
            assert all(-10.0 <= a <= 10.0 for a in etat.axes[b].values())


# ----------------------------------------------------------------------------------------
# §8 Monotonies
# ----------------------------------------------------------------------------------------
def test_monotonies(registre, etat0):
    budgets = [0.25, 0.5, 1.0, 2.0, 4.0]
    pi = [m2.pression_relative(registre, x, 1.0) for x in budgets]
    assert pi == sorted(pi) and m2.pression_relative(registre, 1.0, 1.0) == pytest.approx(0.5)
    qm = [m2.qualite_message(registre, rs, 1.0) for rs in (0.0, 0.04, 0.08, 0.12, 0.2, 0.5)]
    assert qm == sorted(qm) and qm[0] == 0.0
    assert qm[-1] - qm[-2] < 0.15 * qm[-1]  # saturation au-delà d'environ 15 %
    phi = [m2.fraction_realisee(registre, 0.5, 0.5, a, 1) for a in (0.0, 0.3, 0.6, 0.9)]
    assert phi == sorted(phi, reverse=True)
    assert m2.fraction_realisee(registre, 0.5, 0.5, 0.5, 1) > m2.fraction_realisee(registre, 0.5, 0.5, 0.5, 2)
    # Cohérence : viser l'idéal des segments ciblés bat une position qu'ils ne veulent pas.
    env = etat0.sous_etat("env")
    c = campagnes_de(etat0)[PRO]
    proche = dataclasses.replace(c, segments={"pme": 1.0}, objectifs=[{"dimension": "securite", "cible": env.ideaux["pme"]["securite"]}])
    loin = dataclasses.replace(proche, objectifs=[{"dimension": "securite", "cible": 1.5}])
    assert m2.coherence(registre, proche, env.ideaux, {}) > m2.coherence(registre, loin, env.ideaux, {})
    assert m2.coherence(registre, loin, env.ideaux, {}) >= registre.valeur("m02.c_min_coherence")


def _deplacement(registre, etat0, rs):
    campagnes = egaliser(campagnes_de(etat0))
    o = etat0.sous_etat("perceptions").ancres[MARQUE]["ton"]
    campagnes[MARQUE] = dataclasses.replace(campagnes[MARQUE], part_recherche=rs, objectifs=[{"dimension": "ton", "cible": o + 1.5}])
    etat = annee(registre, etat0, campagnes=campagnes, notoriete=notoriete_uniforme(etat0, 0.5))
    return etat.perceptions[MARQUE]["ton"] - o


def test_cas_markstrat_recherche_publicitaire(registre, etat0):
    """Notoriété moyenne, dépense égale à la moyenne : rs = 12 % rapproche au moins 2 fois plus que rs = 4 %."""
    assert _deplacement(registre, etat0, 0.12) >= 2.0 * _deplacement(registre, etat0, 0.04) > 0


def test_modification_produit(registre, etat0):
    """Marque connue (notoriété 0,8) dont la sécurité passe de 5 à 8 : sans campagne, moins de 80 % du chemin en
    un an ; avec une campagne cohérente (cible = nouvelle réalité, idéal du segment visé), au moins 80 %."""
    depart = avec_attributs(etat0, PRO, securite=5)
    prec = annee(registre, etat0, portefeuille=depart, campagnes=egaliser(campagnes_de(etat0), 0.0))
    prec = dataclasses.replace(prec, decalage=figer({b: {k: 0.0 for k in d} for b, d in prec.decalage.items()}))
    prec = dataclasses.replace(prec, base=prec.ancres)
    modifie = avec_attributs(etat0, PRO, securite=8)
    ancien = prec.ancres[PRO]["securite"]
    connue = notoriete_uniforme(etat0, 0.8)

    def chemin(campagnes):
        etat = annee(registre, etat0, prec=prec, campagnes=campagnes, notoriete=connue, portefeuille=modifie)
        nouveau = etat.ancres[PRO]["securite"]
        return (etat.perceptions[PRO]["securite"] - ancien) / (nouveau - ancien)

    campagnes = egaliser(campagnes_de(etat0))
    assert chemin(campagnes) < 0.8
    nouveau = m2.f_k(registre, "dialoq", "securite", 8)
    campagnes[PRO] = dataclasses.replace(
        campagnes[PRO],
        budget_media=8_000_000.0,
        part_recherche=0.15,
        segments={"pme": 1.0},
        objectifs=[{"dimension": "securite", "cible": nouveau}],
    )
    assert chemin(campagnes) >= 0.8


def test_objectif_sur_un_axe(registre, etat0):
    """Un objectif sur l'axe Confiance déplace sécurité et prudence au prorata des saturations, rien d'autre."""
    L = m2.saturations(registre, "dialoq")["confiance"]
    campagnes = egaliser(campagnes_de(etat0))
    ax = etat0.sous_etat("perceptions").axes[MARQUE]["confiance"]
    campagnes[MARQUE] = dataclasses.replace(campagnes[MARQUE], part_recherche=0.1, objectifs=[{"dimension": "confiance", "cible": ax + 1.0}])
    etat = annee(registre, etat0, campagnes=campagnes)
    d = etat.decalage[MARQUE]
    assert d["securite"] > 0 and d["prudence"] > 0
    assert d["securite"] / d["prudence"] == pytest.approx(L["securite"] / L["prudence"])
    assert d["ton"] == d["raisonnement"] == d["memoire"] == 0.0
    assert etat.axes[MARQUE]["confiance"] > ax
    # Axe avec une composante prix : le prix n'est pas déplacé, seul le ton bouge.
    g = m2.ecarts_vises(
        [{"dimension": "accessibilite", "cible": 5.0}], etat0.sous_etat("perceptions").perceptions[MARQUE],
        m2.saturations(registre, "dialoq"), 190.0, 200.0,
    )
    assert {k for k, v in g.items() if v} == {"ton"}


def test_certification_revele_la_realite(registre, etat0):
    prec = decale(etat0.sous_etat("perceptions"), PRO, "securite", base=0.5, delta=0.6)
    prec = decale(prec, PRO, "prudence", base=0.5, delta=0.6)
    etat = annee(registre, etat0, prec=prec, certifiees=frozenset({PRO}))
    assert etat.base[PRO]["securite"] == etat.ancres[PRO]["securite"] == etat.perceptions[PRO]["securite"]
    assert etat.decalage[PRO]["securite"] == 0.0
    assert etat.decalage[PRO]["prudence"] > 0.0  # attribut non réglementable : inchangé par la certification


def test_ecart_de_promesse(registre, etat0):
    sur = annee(registre, etat0, prec=decale(etat0.sous_etat("perceptions"), PRO, "securite", delta=0.6))
    sous = annee(registre, etat0, prec=decale(etat0.sous_etat("perceptions"), PRO, "securite", delta=-0.6))
    assert sur.ecart_promesse[PRO] > 0.0
    assert sous.ecart_promesse[PRO] == 0.0
    assert annee(registre, etat0, prec=decale(etat0.sous_etat("perceptions"), PRO, "ton", delta=0.6)).ecart_promesse[PRO] == 0.0


# ----------------------------------------------------------------------------------------
# Critère E3 : repositionnement borné
# ----------------------------------------------------------------------------------------
def test_repositionnement_borne(registre, etat0):
    """Dix ans de campagne écrasante sur le ton, sans modifier le produit : la perception reste à moins de Δ^max
    de la réalité, et revient vers elle à l'arrêt de la campagne."""
    campagnes = egaliser(campagnes_de(etat0))
    campagnes[MARQUE] = dataclasses.replace(
        campagnes[MARQUE], budget_media=100_000_000.0, part_recherche=0.15, objectifs=[{"dimension": "ton", "cible": 1.0}]
    )
    etat = etat0.sous_etat("perceptions")
    o = etat.ancres[MARQUE]["ton"]
    for _ in range(10):
        etat = annee(registre, etat0, prec=etat, campagnes=campagnes, notoriete=notoriete_uniforme(etat0, 0.3))
    assert o - etat.perceptions[MARQUE]["ton"] == pytest.approx(registre.valeur("m02.delta_max_interieur"))
    arret = egaliser(campagnes_de(etat0))
    for _ in range(3):
        etat = annee(registre, etat0, prec=etat, campagnes=arret)
    assert o - etat.perceptions[MARQUE]["ton"] < 0.5 * registre.valeur("m02.delta_max_interieur")


def test_marque_neuve_ou_inconnue_percue_telle_quelle(registre, etat0):
    prec = decale(etat0.sous_etat("perceptions"), MARQUE, "ton", base=1.0)
    inconnue = {b: dict(v) for b, v in etat0.sous_etat("communication").notoriete.items()}
    inconnue[MARQUE] = {s: 0.0 for s in inconnue[MARQUE]}
    etat = annee(registre, etat0, prec=prec, notoriete=inconnue)
    assert etat.base[MARQUE]["ton"] == etat.ancres[MARQUE]["ton"]
