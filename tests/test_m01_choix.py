"""M01 : propriétés du modèle de choix et faits stylisés (critères d'acceptation de l'incrément E2)."""

import dataclasses

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from scipy.stats import spearmanr

from acastrat.engine import pipeline
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m01_choix as m1
from acastrat.engine.population import tirer_population

DIALOQ = ("grand_public", "etudiants", "independants", "pme", "grands_comptes")

GRAINE = 3


# ----------------------------------------------------------------------------------------
# Outils
# ----------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def etat0(scenario, registre):
    return pipeline.etat_initial(scenario, registre, Graines(GRAINE))


@pytest.fixture(scope="module")
def donnees(etat0, registre):
    return m1.donnees_depuis_etat(etat0, registre, Graines(GRAINE))


def segment(donnees, nom, n=None):
    """(archétypes, offre, paramètres) d'un segment du scénario de test."""
    if n is not None:
        reg = donnees.registre.avec_surcharges({"m01.n_archetypes": n})
        donnees = dataclasses.replace(donnees, registre=reg)
    return m1.preparer_segment(donnees, "dialoq", nom, donnees.v0[nom])


def parts(a, offre, p, h=None):
    """Part de chaque marque dans le potentiel du segment (fidélité donnée, par défaut : aucun client)."""
    prob, _ = m1.probabilites(a, offre, p)
    if h is None:
        h = np.zeros((a.ideaux.shape[0], len(offre.marques) + 1))
        h[:, 0] = 1.0
    return (m1.parts_par_canal(prob, h) @ p.preferences_canaux).mean(axis=0)


def offre_synthetique(perceptions, prix, notoriete=None, couverture=None, c=4):
    b = len(prix)
    return m1.Offre(
        marques=tuple(f"M{i}" for i in range(b)),
        perceptions=np.asarray(perceptions, dtype=float),
        prix_effectif=np.asarray(prix, dtype=float),
        notoriete=np.ones(b) if notoriete is None else np.asarray(notoriete, dtype=float),
        couverture=np.ones((b, c)) if couverture is None else np.asarray(couverture, dtype=float),
        activation=np.zeros(b),
        inertie=np.ones(b),
    )


# ----------------------------------------------------------------------------------------
# Propriétés
# ----------------------------------------------------------------------------------------
@settings(max_examples=40, deadline=None)
@given(
    st.lists(st.tuples(*[st.floats(1, 7)] * 5, st.floats(50, 900), st.floats(0, 1), st.floats(0, 1)), min_size=1, max_size=6),
    st.floats(-5, 5),
)
def test_probabilites_somment_a_un(donnees, marques, v0):
    a, _o, p = segment(donnees, "pme", n=512)
    offre = offre_synthetique([m[:5] for m in marques], [m[5] for m in marques], [m[6] for m in marques],
                              np.array([[m[7]] * 4 for m in marques]))
    prob, prob0 = m1.probabilites(a, offre, dataclasses.replace(p, v0=v0))
    assert np.all(prob >= 0) and np.all(prob <= 1) and np.all(prob0 > 0)
    np.testing.assert_allclose(prob.sum(axis=2) + prob0, 1.0, atol=1e-12)


def test_monotonie_prix_notoriete_couverture(donnees):
    a, offre, p = segment(donnees, "pme")
    base = parts(a, offre, p)
    for b in range(len(offre.marques)):
        plus_cher = offre.prix_effectif.copy()
        plus_cher[b] *= 1.05
        assert parts(a, dataclasses.replace(offre, prix_effectif=plus_cher), p)[b] < base[b]
        connue = offre.notoriete.copy()
        connue[b] = min(1.0, connue[b] + 0.2)
        assert parts(a, dataclasses.replace(offre, notoriete=connue), p)[b] > base[b]
        cov = offre.couverture.copy()
        cov[b, 3] *= 0.5  # intégrateurs, canal préféré des PME
        assert parts(a, dataclasses.replace(offre, couverture=cov), p)[b] < base[b]


def test_marque_inconnue_sans_clients_ne_vend_rien(donnees):
    a, offre, p = segment(donnees, "grand_public")
    notoriete = offre.notoriete.copy()
    notoriete[2] = 0.0
    assert parts(a, dataclasses.replace(offre, notoriete=notoriete), p)[2] == 0.0


def test_rationnement_et_conservation(donnees):
    entrees = []
    for s in ("grand_public", "pme"):
        a, offre, p = segment(donnees, s)
        prob, _ = m1.probabilites(a, offre, p)
        h = np.zeros((a.ideaux.shape[0], len(offre.marques) + 1))
        h[:, 0] = 1.0
        entrees.append(m1.EntreeRationnement(m1.parts_par_canal(prob, h), donnees.potentiel[s], p.preferences_canaux))
    libre = m1.rationner(entrees, np.full(8, np.inf))
    demande = sum(d.sum(axis=1) for d in libre.demande)
    plafonds = demande * np.array([0.5, 2, 2, 0.8, 2, 2, 2, 2])
    r = m1.rationner(entrees, plafonds)
    ventes = sum(v.sum(axis=1) for v in r.ventes)
    assert np.all(ventes <= plafonds * (1 + 1e-12))
    np.testing.assert_allclose(r.ventes_perdues, np.maximum(0, demande - plafonds), rtol=1e-12)
    assert r.reports_recus[0] == 0 and r.reports_recus[3] == 0  # marques saturées : aucun report reçu
    assert r.reports_recus.sum() > 0
    # conservation : ventes + pertes vers l'option extérieure = demande
    vers_exterieur = r.ventes_perdues.sum() - r.reports_recus.sum()
    assert vers_exterieur >= 0
    assert ventes.sum() + vers_exterieur == pytest.approx(demande.sum(), rel=1e-12)
    for h in r.fidelite:
        np.testing.assert_allclose(h.sum(axis=1), 1.0, atol=1e-12)
        assert np.all(h >= 0)


def test_population_reproductible():
    a = tirer_population(Graines(5), "dialoq", "pme", 512, 5)
    b = tirer_population(Graines(5), "dialoq", "pme", 512, 5)
    c = tirer_population(Graines(6), "dialoq", "pme", 512, 5)
    assert np.array_equal(a.e, b.e) and not np.array_equal(a.e, c.e)
    assert abs(a.e.mean()) < 0.01 and abs(a.e.std() - 1) < 0.02


def test_ancrage_de_la_penetration(etat0, registre):
    d, m = etat0.sous_etat("demande"), etat0.sous_etat("marche")
    for s, cible in registre.valeur("m05.penetration_reference").items():
        if s not in DIALOQ:
            continue  # Codeq n'a pas d'offre en période 0 : ancrage sur une offre de référence (test_m10_m05_codeq)
        achats = sum(sum(m.ventes[b][s].values()) for b in m.ventes)
        assert achats / d.potentiel[s] == pytest.approx(cible, abs=1e-3)


# ----------------------------------------------------------------------------------------
# Faits stylisés (M01 §8)
# ----------------------------------------------------------------------------------------
def _demande_par_marque(donnees, etat0, prix=None):
    d = dataclasses.replace(donnees, prix=prix or donnees.prix)
    fid = etat0.sous_etat("marche").fidelite
    total = np.zeros(len(donnees.marques_par_marche["dialoq"]))
    par_segment = {}
    for s in DIALOQ:
        a, offre, p = m1.preparer_segment(d, "dialoq", s, d.v0[s])
        h = m1.fidelite_remappee(fid[s], offre.marques, a.ideaux.shape[0])
        x = parts(a, offre, p, h) * d.potentiel[s]
        par_segment[s] = x
        total += x
    return total, par_segment


def elasticites(donnees, etat0):
    base, base_seg = _demande_par_marque(donnees, etat0)
    marques = donnees.marques_par_marche["dialoq"]
    e, e_seg, poids = [], {s: [] for s in base_seg}, {s: [] for s in base_seg}
    for i, b in enumerate(marques):
        prix = dict(donnees.prix)
        prix[b] *= 1.01
        apres, apres_seg = _demande_par_marque(donnees, etat0, prix)
        e.append(np.log(apres[i] / base[i]) / np.log(1.01))
        for s in base_seg:
            if base_seg[s][i] > 0:
                e_seg[s].append(np.log(apres_seg[s][i] / base_seg[s][i]) / np.log(1.01))
                poids[s].append(base_seg[s][i])
    # par segment : moyenne pondérée par les ventes (les marques marginales du segment pèsent peu)
    return np.array(e), {s: float(np.average(v, weights=poids[s])) for s, v in e_seg.items()}


def test_elasticite_prix_dans_la_fourchette(donnees, etat0, registre):
    e, e_seg = elasticites(donnees, etat0)
    bas, haut = registre.cibles["m01"]["elasticite_prix"]["plage"]
    assert bas <= e.mean() <= haut, (e.round(2), e_seg)
    assert e_seg["grands_comptes"] > e_seg["grand_public"]  # B2B moins sensible au prix
    assert e_seg["grands_comptes"] > e_seg["etudiants"]


def test_elasticite_de_categorie_plus_faible(donnees, etat0):
    base, _ = _demande_par_marque(donnees, etat0)
    prix = {b: v * 1.10 for b, v in donnees.prix.items()}
    apres, _ = _demande_par_marque(donnees, etat0, prix)
    categorie = np.log(apres.sum() / base.sum()) / np.log(1.10)
    e, _ = elasticites(donnees, etat0)
    assert categorie < 0
    assert abs(categorie) < abs(e.mean())


def test_substitution_non_proportionnelle(donnees):
    """Un entrant proche de A prend à A au moins 2 fois plus (en relatif) qu'à une marque C éloignée."""
    a, _o, p = segment(donnees, "independants")
    ideal = p.ideal
    marque_a = ideal + np.array([0.8, 0.0, 0.0, 0.0, 0.0])
    marque_c = ideal + np.array([-0.8, 0.8, 0.0, -0.8, 0.0])
    entrant = marque_a + 0.1
    prix = p.prix_ideal
    avant = parts(a, offre_synthetique([marque_a, marque_c], [prix, prix]), p)
    apres = parts(a, offre_synthetique([marque_a, marque_c, entrant], [prix, prix, prix]), p)
    perte_a = 1 - apres[0] / avant[0]
    perte_c = 1 - apres[1] / avant[1]
    assert perte_a >= 2 * perte_c, (perte_a, perte_c)


def test_deux_clones(donnees, registre):
    """Deux marques identiques obtiennent 1,2 à 1,4 fois la part d'une seule (marché non saturé)."""
    bas, haut = registre.cibles["m01"]["part_deux_clones"]["plage"]
    for s in ("grand_public", "independants", "pme", "grands_comptes"):
        a, _o, p = segment(donnees, s)
        x = np.clip(p.ideal + 1.0, 1, 7)
        for majoration in (1.15, 1.25, 1.35, 1.45):  # premier prix hors saturation (part seule < 10 %)
            prix = p.prix_ideal * majoration
            seule = parts(a, offre_synthetique([x], [prix], [0.5]), p).sum()
            if seule < 0.1:
                break
        assert seule < 0.1
        clones = parts(a, offre_synthetique([x, x], [prix, prix], [0.5, 0.5]), p).sum()
        assert bas <= clones / seule <= haut, (s, clones / seule)


def test_part_decroit_avec_la_distance_a_l_ideal(donnees):
    a, offre, p = segment(donnees, "pme")
    rng = np.random.default_rng(0)
    distances, parts_b = [], []
    for _ in range(40):
        x = np.clip(p.ideal + rng.normal(0, 1.2, size=5), 1, 7)
        q = offre.perceptions.copy()
        q[0] = x
        distances.append(float((p.importances * (x - p.ideal) ** 2).sum()))
        parts_b.append(parts(a, dataclasses.replace(offre, perceptions=q), p)[0])
    rho, _ = spearmanr(distances, parts_b)
    assert rho < -0.8, rho


def test_inertie_un_concurrent_superieur_reprend_les_clients(donnees, registre):
    """Face à un concurrent nettement supérieur, la marque installée perd au moins 50 % de ses clients en 3 périodes."""
    a, _o, p = segment(donnees, "pme")
    installee = np.clip(p.ideal + np.array([1.5, 1.0, -1.5, 1.0, -1.5]), 1, 7)
    offre = offre_synthetique([installee, p.ideal], [p.prix_ideal * 1.2, p.prix_ideal * 1.2])
    n = a.ideaux.shape[0]
    h = np.zeros((n, 3))
    h[:, 1] = 0.5
    h[:, 0] = 0.5
    clients_initiaux = h[:, 1].mean()
    for _ in range(3):
        prob, _ = m1.probabilites(a, offre, p)
        r = m1.rationner([m1.EntreeRationnement(m1.parts_par_canal(prob, h), 1.0, p.preferences_canaux)], np.full(2, np.inf))
        h = r.fidelite[0]
    seuil = registre.cibles["m01"]["perte_clients_superieur"]["min"]
    assert h[:, 1].mean() <= (1 - seuil) * clients_initiaux, h[:, 1].mean() / clients_initiaux


def test_convergence_numerique(donnees):
    for s in ("grand_public", "grands_comptes"):
        a1, o1, p1 = segment(donnees, s, n=1024)
        a8, o8, p8 = segment(donnees, s, n=8192)
        x1, x8 = parts(a1, o1, p1), parts(a8, o8, p8)
        parts1, parts8 = x1 / x1.sum(), x8 / x8.sum()
        assert np.abs(parts1 - parts8).max() < 0.005, (s, np.abs(parts1 - parts8).max())
