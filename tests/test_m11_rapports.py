"""M11 — décomposition causale, analyse des écarts, vues d'équipe, coach et journal (fiche M11 §8)."""

import dataclasses
from types import MappingProxyType

import pytest
from hypothesis import given, settings
from hypothesis import strategies as hs

from acastrat.engine.canonique import json_canonique
from acastrat.engine.etat import figer
from acastrat.engine.etat.visibilite import CONSOLE
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m11_rapports as m11
from acastrat.engine.modules.m09_etudes import Historique
from acastrat.engine.pipeline import simuler_partie
from acastrat.engine.rejeu import decisions_reelles, rejouer
from acastrat.engine.vues import VueEquipe, vue_privee, vue_publique

GRAINE = 42


@pytest.fixture(scope="module")
def partie(scenario, registre):
    """Période 2 : F1 baisse le prix de F1-D-01 de 10 % et achète E1 et E5 ; F2 augmente la publicité de F2-D-01.
    F3 et F4 ne soumettent rien (reconduction)."""
    etats = simuler_partie(scenario, registre, GRAINE, 1)
    d = decisions_reelles(etats[1])
    d["F1"]["mix"]["F1-D-01"]["prix"] *= 0.9
    d["F1"]["etudes"] = [{"type": "E1", "marche": "dialoq"}, {"type": "E5", "marche": "dialoq"}]
    d["F2"]["mix"]["F2-D-01"]["pub"]["budget"] *= 1.5
    etats = simuler_partie(scenario, registre, GRAINE, 3, decisions={2: {"F1": d["F1"], "F2": d["F2"]}})
    return Historique(scenario, registre, Graines(GRAINE), etats)


@pytest.fixture(scope="module")
def rejeux(partie):
    return m11.Rejeux(partie, 2)


def test_rejeu_reel_identique_a_la_partie(partie, scenario, registre):
    for t in (1, 2, 3):
        x = rejouer(partie.etats[t - 1], decisions_reelles(partie.etats[t]), scenario, registre, Graines(GRAINE))
        assert all(json_canonique(x.sous_etats[k]) == json_canonique(partie.etats[t].sous_etats[k]) for k in x.sous_etats)


def test_efficacite_de_la_decomposition(partie, rejeux):
    """H + φ_D + φ_C + φ_E = Y_t − Y_{t−1} à 10⁻⁹ près (relatif), pour chaque indicateur de chaque entreprise."""
    for f in rejeux.entreprises:
        d = m11.decomposition(partie, f, 2, rejeux)
        assert d["indicateurs"]
        for cle, v in d["indicateurs"].items():
            somme = v["herite"] + v["decisions"] + v["concurrents"] + v["environnement"]
            assert somme == pytest.approx(v["apres"] - v["avant"], rel=1e-9, abs=1e-6), (f, cle)
    assert rejeux.nombre <= 3 + 4 * 4  # rejeux communs mis en cache


def test_nullite_sans_changement_de_decisions(partie, rejeux):
    """F3 et F4 reconduisent leurs décisions : leur groupe « décisions » reçoit exactement 0."""
    for f in ("F3", "F4"):
        for v in m11.decomposition(partie, f, 2, rejeux)["indicateurs"].values():
            assert v["decisions"] == 0.0


def test_nullite_des_concurrents_qui_reconduisent(partie):
    """En période 3, personne ne soumet de décision : φ_C = 0 pour chacun."""
    r = m11.Rejeux(partie, 3)
    for f in r.entreprises:
        for v in m11.decomposition(partie, f, 3, r)["indicateurs"].values():
            assert v["concurrents"] == pytest.approx(0.0, abs=1e-9) and v["decisions"] == pytest.approx(0.0, abs=1e-9)


def test_signe_et_detail_par_levier(partie, rejeux):
    """Une baisse de prix isolée donne une contribution positive du levier prix aux ventes ; les leviers somment à φ_D."""
    d = m11.decomposition(partie, "F1", 2, rejeux)["indicateurs"]["F1-D-01:sieges"]
    assert d["decisions"] > 0
    leviers = m11.detail_par_levier(partie, "F1", 2, rejeux, indicateur="F1-D-01:sieges")["F1-D-01:sieges"]
    assert leviers["prix"] > 0
    assert sum(leviers.values()) == pytest.approx(d["decisions"], rel=1e-9)
    assert leviers["distribution"] == pytest.approx(0.0, abs=1e-6)


def test_decisions_hybrides_extremes(rejeux):
    ref, reel = rejeux.ref["F1"], rejeux.reel["F1"]
    assert m11.decisions_hybrides(ref, reel, m11.TOUS) == reel
    assert m11.decisions_hybrides(ref, reel, frozenset()) == ref
    prix = m11.decisions_hybrides(ref, reel, frozenset({"prix"}))
    assert prix["mix"]["F1-D-01"]["prix"] == reel["mix"]["F1-D-01"]["prix"] != ref["mix"]["F1-D-01"]["prix"]
    assert prix["etudes"] == ref["etudes"] == []


def test_decomposition_sans_effet_de_bord(partie):
    avant = [e.empreinte() for e in partie.etats]
    r = m11.Rejeux(partie, 2)
    m11.decomposition(partie, "F2", 2, r)
    assert [e.empreinte() for e in partie.etats] == avant


def test_barres_equipe_arrondies_et_declarees_exactes(partie, rejeux, registre):
    d = m11.decomposition(partie, "F1", 2, rejeux)
    b = m11.barres_equipe(registre, d)
    assert b["visibilite"] == "exact_declare"
    part = b["indicateurs"]["F1-D-01:part_valeur"]
    assert all(abs(x * 10 - round(x * 10)) < 1e-9 for x in part.values() if x is not None)
    cn = b["indicateurs"]["division:contribution_nette"]
    assert all(x % 1000 == 0 for x in cn.values() if x is not None)


def test_analyse_des_ecarts_exacte(partie):
    for f in ("F1", "F2", "F3"):
        e = m11.analyse_des_ecarts(partie, f, 2)
        for v in e["par_marque"].values():
            assert sum(v["effets"].values()) == pytest.approx(v["variation"], abs=1e-6)
        div = e["division"]
        assert div["effets_marques"] + sum(div["autres_lignes"].values()) == pytest.approx(div["variation_contribution_nette"], abs=1e-6)
    assert m11.analyse_des_ecarts(partie, "F1", 1) is None  # pas de compte de résultat en période 0
    effets = m11.analyse_des_ecarts(partie, "F1", 2)["par_marque"]["F1-D-01"]["effets"]
    assert effets["prix"] < 0 < effets["part"]  # baisse de prix : moins de marge unitaire, plus de part


def test_score_d_intervalle_cas_calcules_a_la_main():
    assert m11.score_intervalle(90, 110, 100, 0.2) == 20
    assert m11.score_intervalle(90, 110, 120, 0.2) == pytest.approx(20 + 10 * 10)
    assert m11.score_intervalle(90, 110, 80, 0.2) == pytest.approx(20 + 10 * 10)


def test_journal_prevu_realise(partie, registre):
    reel = m11.actualites(partie, 2)["marches"]["dialoq"]["marques"][0]
    journal = {2: {"previsions": [
        {"indicateur": "ventes", "marque": reel["marque"], "valeur": reel["sieges"] * 1.2, "intervalle": [0, reel["sieges"] * 0.5]},
        {"indicateur": "part_valeur", "marque": reel["marque"], "valeur": reel["part_valeur"],
         "intervalle": [0, 1]},
    ]}}
    vue = m11.vue_equipe(partie, "F1", 2, journal)
    ev = m11.evaluer_journal(vue, 2, registre.valeur("m11.alpha_intervalle"))
    assert ev["mape"] == pytest.approx(0.1)
    assert ev["biais"] == pytest.approx(0.1)
    assert ev["couverture"] == 0.5
    coach = m11.coach(vue, registre)
    assert "CO-PREV" not in {m["id"] for m in coach["journalises"]}  # 10 % < seuil de 30 %


# ----------------------------------------------------------------------------------------
# Vues d'équipe et non-fuite
# ----------------------------------------------------------------------------------------
def test_vues_sans_champ_console(partie):
    for etat in partie.etats:
        for vue in (vue_publique(etat), vue_privee(etat, "F1")):
            for nom, contenu in vue["sous_etats"].items():
                classe = type(etat.sous_etat(nom))
                consoles = {f.name for f in dataclasses.fields(classe) if f.metadata["visibilite"] == CONSOLE}
                assert not (set(contenu) & consoles), (nom, set(contenu) & consoles)


def test_vue_privee_ne_contient_rien_d_une_autre_entreprise(partie):
    for etat in partie.etats[1:]:
        texte = json_canonique(vue_privee(etat, "F1"))
        assert "F2" not in texte and "F3" not in texte and "F4" not in texte
        assert "F1-D-01" in texte


def _perturber(etat, facteur):
    """Multiplie toutes les valeurs numériques des champs console, et les données privées de F2 (hors ventes publiées)."""

    def mult(v):
        if isinstance(v, float):
            return v * facteur
        if isinstance(v, (MappingProxyType, dict)):
            return {k: mult(x) for k, x in v.items()}
        return v

    sous_etats = {}
    for nom, se in etat.sous_etats.items():
        changements = {f.name: figer(mult(getattr(se, f.name))) for f in dataclasses.fields(se)
                       if f.metadata["visibilite"] == CONSOLE and not hasattr(getattr(se, f.name), "shape")}
        if nom == "capacite":
            changements["plafond"] = figer({b: (v * facteur if b.startswith("F2") else v) for b, v in se.plafond.items()})
        if nom == "distribution":
            changements["effectifs"] = figer({b: ({c: n + 1 for c, n in v.items()} if b.startswith("F2") else v)
                                              for b, v in se.effectifs.items()})
        sous_etats[nom] = dataclasses.replace(se, **changements)
    return dataclasses.replace(etat, sous_etats=figer(sous_etats))


@settings(max_examples=8, deadline=None)
@given(facteur=hs.floats(min_value=0.5, max_value=2.0).filter(lambda x: abs(x - 1.0) > 1e-3))
def test_non_fuite_du_coach_et_des_vues(partie, registre, facteur):
    """Modifier une variable hors de 𝓘_{F1,1} (valeurs internes, données privées de F2) ne change ni la vue de F1
    ni aucun message du coach. (Période 1 : aucune étude achetée, seules les études gratuites de la période 0.)"""
    reference = m11.vue_equipe(partie, "F1", 1)
    etats = list(partie.etats)
    etats[1] = _perturber(etats[1], facteur)
    assert json_canonique(etats[1]) != json_canonique(partie.etats[1])
    perturbee = m11.vue_equipe(dataclasses.replace(partie, etats=etats), "F1", 1)
    assert json_canonique(perturbee) == json_canonique(reference)
    assert m11.coach(perturbee, registre) == m11.coach(reference, registre)


def test_le_coach_ne_lit_que_la_vue(partie, registre):
    with pytest.raises(TypeError):
        m11.coach(partie, registre)
    assert isinstance(m11.vue_equipe(partie, "F1", 1), VueEquipe)


def test_coach_rupture_plafond_et_profils(scenario, registre):
    etats = simuler_partie(scenario, registre, GRAINE, 1)
    d = decisions_reelles(etats[1])
    d["F1"]["mix"]["F1-D-01"]["plan_capacite"] = 50000  # capacité très insuffisante
    etats = simuler_partie(scenario, registre, GRAINE, 2, decisions={2: {"F1": d["F1"]}})
    h = Historique(scenario, registre, Graines(GRAINE), etats)
    vue = m11.vue_equipe(h, "F1", 2)
    c = m11.coach(vue, registre)
    assert "CO-RUPT" in {m["id"] for m in c["affiches"]}
    assert len(c["affiches"]) <= registre.valeur("m11.coach_max_messages")
    assert c["affiches"][0]["gravite"] == "alerte"
    assert all("passez" not in m["texte"].lower() for m in c["journalises"])  # jamais de valeur prescrite
    masque = m11.coach(vue, registre, profil="executive_mba")
    assert masque["affiches"] == [] and masque["journalises"] == c["journalises"]
    assert m11.coach_actif(registre, "mba", 2) and not m11.coach_actif(registre, "mba", 3)


def test_actualites_publiques_coherentes(partie):
    a = m11.actualites(partie, 2)
    marques = a["marches"]["dialoq"]["marques"]
    assert sum(m["part_volume"] for m in marques) == pytest.approx(1.0)
    assert sum(m["part_valeur"] for m in marques) == pytest.approx(1.0)
    assert a["marches"]["codeq"]["marques"] == []
    assert {e["entreprise"] for e in a["entreprises"]} == {"F1", "F2", "F3", "F4"}
