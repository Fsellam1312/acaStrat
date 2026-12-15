"""M09 — études de marché : propriétés statistiques, biais voulus, syndication, non-fuite (fiche M09 §7 et §8)."""

import numpy as np
import pytest

from acastrat.engine.canonique import empreinte, json_canonique
from acastrat.engine.erreurs import ErreurPipeline
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m09_etudes as m9
from acastrat.engine.modules import m09_statistiques as st
from acastrat.engine.pipeline import simuler_partie
from acastrat.engine.rejeu import decisions_reelles

GRAINE = 42


@pytest.fixture(scope="module")
def partie(scenario, registre):
    etats = simuler_partie(scenario, registre, GRAINE, 1)
    d = decisions_reelles(etats[1])
    d["F1"]["etudes"] = [{"type": "E1", "marche": "dialoq"}, {"type": "E5", "marche": "dialoq", "renforce": True}]
    d["F2"]["etudes"] = [{"type": "E1", "marche": "dialoq"}, {"type": "E10", "marche": "dialoq"}]
    etats = simuler_partie(scenario, registre, GRAINE, 2, decisions={2: {"F1": d["F1"], "F2": d["F2"]}})
    return m9.Historique(scenario, registre, Graines(GRAINE), etats)


@pytest.fixture(scope="module")
def terrain(partie):
    return m9.construire_terrain(partie, 2, "dialoq")


def test_wilson_valeurs_de_reference():
    p, bas, haut = st.wilson(5, 10)
    assert p == 0.5 and bas == pytest.approx(0.2366, abs=1e-4) and haut == pytest.approx(0.7634, abs=1e-4)
    p, bas, haut = st.wilson(0, 20)
    assert p == 0 and bas == 0 and haut == pytest.approx(0.1611, abs=1e-4)


def test_couverture_des_intervalles_e1(partie, terrain, registre):
    """Sur 2 000 graines, les IC à 95 % de la notoriété et des intentions contiennent la vraie valeur 94 à 96 % du temps."""
    cible = registre.cibles["m09"]["couverture_ic95"]
    verites = m9.verites_e1(terrain, registre.valeur("m03.nu_spontanee"))
    couverts = {"assistee": [0, 0], "spontanee": [0, 0], "intentions": [0, 0]}
    for g in range(cible["graines"]):
        r = m9._e1(partie, terrain, np.random.default_rng(g), 3000)
        for l in r["notoriete"]:
            for nom in ("assistee", "spontanee"):
                bas, haut = l[f"{nom}_ic"]
                couverts[nom][0] += bas <= verites[nom][(l["marque"], l["segment"])] <= haut
                couverts[nom][1] += 1
        for l in r["intentions"]:
            bas, haut = l["ic"]
            couverts["intentions"][0] += bas <= verites["intentions"][(l["marque"], l["segment"])] <= haut
            couverts["intentions"][1] += 1
    for nom, (k, n) in couverts.items():
        assert cible["plage"][0] <= k / n <= cible["plage"][1], (nom, k / n)


def test_couverture_du_taux_de_reachat(partie, terrain, registre):
    plage = registre.cibles["m09"]["couverture_ic95"]["plage"]
    verites = m9.verites_e2(terrain)["reachat"]
    k = n = 0
    for g in range(1000):
        for l in m9._e2(partie, terrain, np.random.default_rng(g), 800)["reachat"]:
            k += l["ic"][0] <= verites[l["marque"]] <= l["ic"][1]
            n += 1
    assert plage[0] <= k / n <= plage[1]


def test_echantillon_renforce_divise_l_erreur_par_deux(partie):
    simple = m9.etude(partie, "E5", "dialoq", 2)
    renforce = m9.etude(partie, "E5", "dialoq", 2, renforce=True)
    assert renforce["n"] == 4 * simple["n"]
    ratios = [r["erreur_type"] / s["erreur_type"] for s, r in zip(simple["tableaux"]["ideaux"], renforce["tableaux"]["ideaux"])
              if s["erreur_type"] > 0]
    assert np.median(ratios) == pytest.approx(0.5, rel=0.1)


def test_biais_de_desirabilite_sociale(partie, terrain, registre):
    """L'importance déclarée de la sécurité est surdéclarée de δ_SD (à ±10 %) ; les autres attributs ne bougent pas."""
    delta = registre.valeur("m09.desirabilite_sociale")
    k = terrain.attributs.index("securite")
    ecarts, autres = [], []
    for g in range(40):
        avec = m9._e5_coeur(partie, terrain, np.random.default_rng(g), 600)["importances"]
        sans = m9._e5_coeur(partie, terrain, np.random.default_rng(g), 600, biais_sd=0.0)["importances"]
        ecarts += [avec[s][:, k].mean() - sans[s][:, k].mean() for s in avec]
        autres += [np.abs(avec[s][:, :k] - sans[s][:, :k]).max() for s in avec]
    assert np.mean(ecarts) == pytest.approx(delta, rel=0.1)
    assert max(autres) == 0


def test_biais_d_attribution_au_dernier_contact(registre):
    """Le digital payant reçoit (1 + biais) fois le poids que lui donnerait une attribution neutre."""
    biais = registre.valeur("m09.biais_attribution")
    g = {"pme": {"traditionnels": 5.0, "evenements": 2.0, "digital_payant": 4.0, "contenus": 3.0, "rp_influence": 1.0}}
    avec = m9.attribution(registre, {"pme": 1000.0}, g)
    sans = m9.attribution(registre, {"pme": 1000.0}, g, biais=0.0)
    cote = lambda p: p["digital_payant"] / (1.0 - p["digital_payant"])
    assert cote(avec) / cote(sans) == pytest.approx(1.0 + biais, rel=1e-12)
    assert avec["traditionnels"] == 0.0  # la publicité traditionnelle n'est jamais le dernier contact


def test_biais_d_optimisme_codeq(partie, registre):
    assert m9.biais_optimisme(partie, 2, "dialoq") == 0.0
    eveil = partie.etats[2].sous_etat("demande").eveil
    moyen = sum(eveil[s] for s in ("pionniers", "startups", "equipes_entreprise")) / 3
    assert 0 < moyen < 0.1  # signaux faibles avant tout lancement (M05 §4.4)
    assert m9.biais_optimisme(partie, 2, "codeq") == pytest.approx(registre.valeur("m09.biais_optimisme_codeq") * (1 - moyen))
    vrai = m9.projection(partie, 2, "dialoq", 1)
    ratios = []
    for g in range(400):
        r = m9._e14(partie, 2, "dialoq", np.random.default_rng(g))
        ratios += [l["acheteurs_potentiels"] / vrai[l["segment"]] for l in r["prevision"] if l["horizon"] == "t+1" and l["segment"] in vrai]
    assert np.median(ratios) == pytest.approx(1.0, abs=0.01)


def test_carte_perceptuelle_procrustes(partie, terrain, registre):
    """Avec au moins 5 marques, la configuration estimée corrèle à plus de 0,9 avec la carte réelle dans plus de 90 % des graines."""
    cible = registre.cibles["m09"]["procrustes"]
    vraies = partie.etats[2].sous_etat("perceptions").axes
    axes = list(vraies[terrain.marques[0]])
    reel = np.array([[vraies[b][a] for a in axes] for b in terrain.marques])
    reussites = []
    for g in range(40):
        r = m9._e6(partie, terrain, np.random.default_rng(g), 200)
        est = {(l["marque"], l["axe"]): l["coordonnee"] for l in r["marques"]}
        x = np.array([[est[(b, a)] for a in axes] for b in terrain.marques])
        reussites.append(st.correlation(st.procrustes(x, reel), reel) > cible["min"])
    assert np.mean(reussites) >= cible["frequence_min"]


def test_conjointe_ordre_des_importances(partie, terrain, registre):
    cible = registre.cibles["m09"]["ordre_conjointe"]["frequence_min"]
    verites = m9.verites_e7(partie, terrain)
    corrects = []
    for g in range(40):
        r = m9._e7(partie, terrain, np.random.default_rng(g), 300)
        for s, vrai in verites.items():
            est = [l["importance"] for l in r["importances"] if l["segment"] == s]
            corrects.append(st.ordre_identique(est, vrai))
    assert np.mean(corrects) >= cible


def test_plan_l16_orthogonal():
    plan = st.plan_l16()
    assert plan.shape == (16, 5)
    for i in range(5):
        for j in range(i + 1, 5):
            paires = {(a, b) for a, b in zip(plan[:, i], plan[:, j])}
            assert len(paires) == 16  # chaque couple de niveaux apparaît exactement une fois


def test_experimentations_signe_et_absence_d_effet_de_bord(partie):
    avant = [e.empreinte() for e in partie.etats]
    for type_etude, levier in (("E12", "pub"), ("E13", "force_commerciale")):
        r = m9.etude(partie, type_etude, "dialoq", 2, acheteur="F1")
        assert {l["marque"] for l in r["tableaux"]["effets"]} == {"F1-D-01", "F1-D-02"}
        for l in r["tableaux"]["effets"]:
            vrai = m9.effet_experimentation(partie, 2, l["marque"], levier)[l["indicateur"]]
            assert np.sign(l["variation"]) == np.sign(vrai)
    pub = m9.effet_experimentation(partie, 2, "F1-D-01", "pub")
    assert pub["notoriete"] > 0 and pub["part_volume"] > 0
    assert [e.empreinte() for e in partie.etats] == avant


def test_syndication_et_determinisme(partie, scenario, registre):
    """Deux acheteurs voient les mêmes chiffres ; acheter ne change pas le marché ; même graine → même étude."""
    f1 = m9.etudes_livrees(partie, "F1", 2)
    f2 = m9.etudes_livrees(partie, "F2", 2)
    assert json_canonique(f1[0]) == json_canonique(f2[0])  # E1 dialoq
    sans_achat = simuler_partie(scenario, registre, GRAINE, 2)
    for nom in ("marche", "communication", "perceptions", "distribution", "capacite"):
        assert empreinte(sans_achat[2].sous_etat(nom)) == empreinte(partie.etats[2].sous_etat(nom))
    autre = m9.Historique(scenario, registre, Graines(GRAINE), sans_achat)
    assert json_canonique(m9.etude(autre, "E1", "dialoq", 2)) == json_canonique(f1[0])


def test_romi_reserve_au_proprietaire(partie):
    romi = m9.etudes_livrees(partie, "F2", 2)[1]["tableaux"]["romi"]
    assert romi and {l["marque"][:2] for l in romi} == {"F2"}


def test_schema_refuse_un_champ_non_declare(partie):
    r = m9.etude(partie, "E1", "dialoq", 2)
    r["tableaux"]["notoriete"][0]["vraie_valeur"] = 0.5
    with pytest.raises(ErreurPipeline, match="non déclaré"):
        m9.verifier_schema(r)
    r = m9.etude(partie, "E1", "dialoq", 2)
    r["tableaux"]["secret"] = []
    with pytest.raises(ErreurPipeline, match="non déclaré"):
        m9.verifier_schema(r)


def test_toutes_les_etudes_respectent_leur_schema(partie):
    for type_etude, schema in m9.SCHEMAS.items():
        r = m9.etude(partie, type_etude, "dialoq", 2, acheteur="F1")
        assert not r["sans_objet"]
        assert set(r["tableaux"]) <= set(schema)
        for nature in (n for colonnes in schema.values() for n in colonnes.values()):
            assert nature in m9.NATURES


def test_non_fuite_les_estimations_different_des_valeurs_internes(partie):
    """Sur plusieurs graines, aucune estimation n'égale la valeur interne correspondante (champs exacts exceptés)."""
    etat = partie.etats[2]
    a = etat.sous_etat("communication").notoriete
    q = etat.sous_etat("perceptions").perceptions
    cov = etat.sous_etat("distribution").couverture
    for g in (1, 2, 3):
        h = m9.Historique(partie.scenario, partie.registre, Graines(g), partie.etats)
        e1 = m9.etude(h, "E1", "dialoq", 2)
        assert all(l["assistee"] != a[l["marque"]][l["segment"]] for l in e1["tableaux"]["notoriete"] if l["segment"] != "total")
        e5 = m9.etude(h, "E5", "dialoq", 2)
        assert all(l["moyenne"] != q[l["marque"]][l["attribut"]] for l in e5["tableaux"]["perceptions"])
        e4 = m9.etude(h, "E4", "dialoq", 2)
        assert all(l["p"] != cov[l["marque"]][l["canal"]] for l in e4["tableaux"]["couverture"] if 0 < cov[l["marque"]][l["canal"]] < 1)
        formulaires = {b: d.formulaires for d in etat.decisions_appliquees.values() for b in d.formulaires["mix"]}
        e9 = m9.etude(h, "E9", "dialoq", 2)
        for l in e9["tableaux"]["effectifs"]:
            reel = formulaires[l["marque"]]["force_commerciale"][l["marque"]]["etp_" + l["canal"]]
            assert reel == 0 or l["etp"] != reel


def test_etudes_sans_objet_et_gratuites(partie):
    assert m9.etude(partie, "E1", "codeq", 2)["sans_objet"]
    assert m9.etude(partie, "E12", "dialoq", 0)["sans_objet"]
    gratuites = m9.etudes_livrees(partie, "F3", 0)
    assert [(e["type"], e["marche"]) for e in gratuites] == [
        (t, m) for m in ("codeq", "dialoq") for t in m9.GRATUITES_PERIODE_0
    ]
