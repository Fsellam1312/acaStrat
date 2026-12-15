"""Serveur de partie (Phase 3, incrément P1) : API des équipes et de la console, cycle d'une période, reprise."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from acastrat.app.serveur import Config, creer_app
from acastrat.engine.registre import chemin_registre_par_defaut
from acastrat.outils.cli import executer

from .conftest import SCENARIO_TEST

H = {"X-Acastrat": "1"}
PLACES = {"F1": "humain", "F2": "volume:normal", "F3": "defenseur:normal", "F4": "humain"}


def _config(tmp_path):
    return Config(base=tmp_path / "base.sqlite", scenarios=SCENARIO_TEST.parent, hotes_console=frozenset({"testclient"}), processus=False)


@pytest.fixture
def serveur(tmp_path):
    with TestClient(creer_app(_config(tmp_path))) as c:
        yield c


def _console(c, mot_de_passe="secret-prof"):
    assert c.get("/api/v1/console/acces").json() == {"mot_de_passe_defini": False, "connecte": False}
    assert c.post("/api/v1/console/mot-de-passe", json={"mot_de_passe": mot_de_passe}, headers=H).status_code == 200
    assert c.get("/api/v1/console/acces").json()["connecte"]


def _session(c, periodes=2, graine=5):
    r = c.post("/api/v1/console/sessions", headers=H, json={"nom": "Test", "scenario": SCENARIO_TEST.name, "periodes": periodes,
                                                            "graine": graine, "places": PLACES})
    assert r.status_code == 200, r.text
    return {e["entreprise"]: e["code"] for e in r.json()["equipes"]}


def _equipe(app, code, pseudo="Ana"):
    c = TestClient(app)
    r = c.post("/api/v1/equipe/connexion", json={"code": code.lower(), "pseudo": pseudo}, headers=H)
    assert r.status_code == 200, r.text
    return c


def test_console_reservee_au_poste_local_et_au_mot_de_passe(tmp_path):
    config = _config(tmp_path)
    config.hotes_console = frozenset({"127.0.0.1"})
    with TestClient(creer_app(config)) as c:
        assert c.get("/api/v1/console/acces").status_code == 403
    with TestClient(creer_app(_config(tmp_path))) as c:
        assert c.get("/api/v1/console/etat").status_code == 401
        _console(c)
        assert c.post("/api/v1/console/mot-de-passe", json={"mot_de_passe": "autre-mdp"}, headers=H).status_code == 409
        c.cookies.clear()
        assert c.post("/api/v1/console/connexion", json={"mot_de_passe": "mauvais-mdp"}, headers=H).status_code == 401
        assert c.post("/api/v1/console/connexion", json={"mot_de_passe": "secret-prof"}, headers=H).status_code == 200
        assert c.get("/api/v1/console/etat").json()["session"] is None
        sc = c.get(f"/api/v1/console/scenarios/{SCENARIO_TEST.name}").json()
        assert [e["id"] for e in sc["entreprises"]] == ["F1", "F2", "F3", "F4"]
        assert c.post("/api/v1/console/periode/cloturer").status_code == 403  # sans en-tête d'écriture


def test_cycle_complet_d_une_partie(serveur):
    c = serveur
    _console(c)
    codes = _session(c)
    assert sorted(codes) == ["F1", "F4"] and all(len(x) == 8 for x in codes.values())
    f1 = _equipe(c.app, codes["F1"])
    etat = f1.get("/api/v1/equipe/etat").json()
    assert (etat["entreprise"], etat["periode"], etat["statut"], etat["publiee"], etat["pseudo"]) == ("F1", 1, "ouverte", 0, "Ana")

    # Rapport de la période 0, formulaire prérempli de la période 1.
    assert f1.get("/api/v1/equipe/rapports").json() == {"periodes": [0]}
    r0 = f1.get("/api/v1/equipe/rapports/0").json()
    assert r0["entreprise"] == "F1" and r0["periode"] == 0
    assert f1.get("/api/v1/equipe/rapports/1").status_code == 404
    form = f1.get("/api/v1/equipe/formulaire").json()
    assert form["version"] == 0 and form["modifiable"] and not form["soumis"]
    assert [m["id"] for m in form["aide"]["marques"]] == ["F1-D-01", "F1-D-02"]
    assert form["aide"]["budget"] > 0 and "dialoq" in form["aide"]["regles"]["marches"]

    # Vérifier : erreur localisée par son chemin ; enregistrer avec numéro de version ; soumettre.
    d = form["decisions"]
    d["mix"]["F1-D-01"]["pub"]["segments"] = {"grand_public": 0.5}
    v = f1.post("/api/v1/equipe/verifier", json={"decisions": d}, headers=H).json()
    assert not v["ok"] and v["erreur"]["chemin"] == "mix.F1-D-01.pub.segments"
    d["mix"]["F1-D-01"]["pub"]["segments"] = {"grand_public": 1.0}
    d["mix"]["F1-D-01"]["prix"] = 180.0
    v = f1.post("/api/v1/equipe/verifier", json={"decisions": d}, headers=H).json()
    assert v["ok"] and v["validation"]["engagements_avant"] > 0
    assert f1.put("/api/v1/equipe/formulaire", json={"version": 0, "decisions": d}, headers=H).json() == {"version": 1, "soumis": False}
    coequipier = _equipe(c.app, codes["F1"], "Bo")
    assert coequipier.put("/api/v1/equipe/formulaire", json={"version": 0, "decisions": d}, headers=H).status_code == 409
    s = f1.post("/api/v1/equipe/soumettre", json={"version": 1}, headers=H)
    assert s.status_code == 200 and s.json()["soumis"]
    assert c.get("/api/v1/console/etat").json()["equipes"][0]["soumis"]

    # F4 enregistre un jeu invalide et ne le corrige pas : il sera joué en reconduction.
    f4 = _equipe(c.app, codes["F4"])
    d4 = f4.get("/api/v1/equipe/formulaire").json()["decisions"]
    d4["mix"]["F4-D-01"]["pub"]["medias"] = {"contenus": 0.3}
    assert f4.put("/api/v1/equipe/formulaire", json={"version": 0, "decisions": d4}, headers=H).status_code == 200
    assert f4.post("/api/v1/equipe/soumettre", json={"version": 1}, headers=H).status_code == 422

    # Clôture : saisie refusée, résultats invisibles avant publication.
    e = c.post("/api/v1/console/periode/cloturer", headers=H).json()
    assert e["session"]["statut"] == "simulee"
    assert f1.put("/api/v1/equipe/formulaire", json={"version": 1, "decisions": d}, headers=H).status_code == 423
    assert f1.get("/api/v1/equipe/rapports/1").status_code == 404
    console = c.get("/api/v1/console/rapports/1/F4").json()["console"]
    assert console["brouillons_refuses"]["F4"]["chemin"] == "mix.F4-D-01.pub.medias"
    assert set(console["bots"]) == {"F2", "F3"} and console["bots"]["F2"]["raisonnement"]

    # Publication : rapport de la période 1, formulaire de la période 2.
    e = c.post("/api/v1/console/periode/publier", headers=H).json()
    assert (e["session"]["periode"], e["session"]["statut"], e["session"]["publiee"]) == (2, "ouverte", 1)
    r1 = f1.get("/api/v1/equipe/rapports/1").json()
    assert r1["periode"] == 1 and r1["rapport"]["decisions"]["formulaires"]["mix"]["F1-D-01"]["prix"] == 180.0
    assert f1.get("/api/v1/equipe/formulaire").json()["periode"] == 2

    # Dernière période, fin de partie, manifeste rejouable par le moteur seul.
    assert c.post("/api/v1/console/periode/cloturer", headers=H).status_code == 200
    e = c.post("/api/v1/console/periode/publier", headers=H).json()
    assert e["session"]["statut"] == "terminee"
    m = c.get("/api/v1/console/manifeste").json()
    decisions = {int(t): d for t, d in m["decisions"].items()}
    etats = executer(m["registre"], m["scenario"], m["graine"], m["periodes"], decisions,
                     {int(t): a for t, a in m["console"].items()}).etats
    assert [e.empreinte() for e in etats] == [m["empreintes"][str(t)] for t in range(3)]


def test_non_fuite_des_routes_d_equipe(serveur):
    c = serveur
    _console(c)
    codes = _session(c, periodes=1)
    f1 = _equipe(c.app, codes["F1"])
    c.post("/api/v1/console/periode/cloturer", headers=H)
    c.post("/api/v1/console/periode/publier", headers=H)
    for route in ("/api/v1/equipe/etat", "/api/v1/equipe/rapports/0", "/api/v1/equipe/rapports/1", "/api/v1/equipe/formulaire"):
        texte = f1.get(route).text
        assert '"console"' not in texte and "budget_requis" not in texte and "intensite_min" not in texte, route
        assert codes["F4"] not in texte
    for route in ("/api/v1/console/etat", "/api/v1/console/manifeste", "/api/v1/console/rapports/1/F1"):
        assert f1.get(route).status_code in (401, 403)
    rapport = f1.get("/api/v1/equipe/rapports/1").json()
    assert rapport["entreprise"] == "F1"
    assert "F4" not in json.dumps(rapport["rapport"])  # rapport d'entreprise privé : rien d'une autre équipe


def test_code_inconnu_limite_et_code_renouvele(serveur):
    c = serveur
    _console(c)
    codes = _session(c, periodes=1)
    anonyme = TestClient(c.app)
    assert anonyme.get("/api/v1/equipe/etat").status_code == 401
    for _ in range(10):
        assert anonyme.post("/api/v1/equipe/connexion", json={"code": "ZZZZZZZZ"}, headers=H).status_code == 401
    assert anonyme.post("/api/v1/equipe/connexion", json={"code": codes["F1"]}, headers=H).status_code == 429
    c.app.state.limite.echecs.clear()  # les clients de test partagent une adresse
    f1 = _equipe(c.app, codes["F1"])
    assert f1.get("/api/v1/equipe/etat").status_code == 200
    c.post("/api/v1/console/equipes/F1/code", headers=H)
    assert f1.get("/api/v1/equipe/etat").status_code == 401


def test_reprise_apres_redemarrage(tmp_path):
    """Un redémarrage du serveur (processus de calcul vide) reconstruit la partie à partir des décisions."""
    config = _config(tmp_path)
    executeur = ThreadPoolExecutor(1)
    from acastrat.app import moteur

    with TestClient(creer_app(config, executeur)) as c:
        _console(c)
        codes = _session(c, periodes=3)
        c.post("/api/v1/console/periode/cloturer", headers=H)
        c.post("/api/v1/console/periode/publier", headers=H)
    moteur._PARTIES.clear()
    with TestClient(creer_app(config, executeur)) as c:
        c.post("/api/v1/console/connexion", json={"mot_de_passe": "secret-prof"}, headers=H)
        f1 = _equipe(c.app, codes["F1"])
        d = f1.get("/api/v1/equipe/formulaire").json()["decisions"]
        assert f1.post("/api/v1/equipe/verifier", json={"decisions": d}, headers=H).json()["ok"]
        e = c.post("/api/v1/console/periode/cloturer", headers=H).json()
        assert e["session"]["statut"] == "simulee"
        # Rouvrir annule la période simulée ; la reclôturer redonne le même état.
        empreinte = c.get("/api/v1/console/manifeste").json()["empreintes"]["2"]
        assert c.post("/api/v1/console/periode/rouvrir", headers=H).json()["session"]["statut"] == "ouverte"
        c.post("/api/v1/console/periode/cloturer", headers=H)
        assert c.get("/api/v1/console/manifeste").json()["empreintes"]["2"] == empreinte
    executeur.shutdown()


def test_interface_et_ping(serveur):
    assert serveur.get("/ping").json() == {"acastrat": "ok"}
    assert serveur.get("/api/v1/inconnue").status_code in (404, 405)
    r = serveur.get("/console")
    assert r.status_code in (200, 503)


def test_registre_par_defaut_lisible():
    assert Path(chemin_registre_par_defaut()).is_file()


def test_formulaire_detaille_controle_budget_et_journal(serveur):
    """P2 : détail des engagements, coupes en euros, journal nettoyé, décisions appliquées à la clôture."""
    c = serveur
    _console(c)
    codes = _session(c)
    f1 = _equipe(c.app, codes["F1"])
    form = f1.get("/api/v1/equipe/formulaire").json()
    aide, d = form["aide"], form["decisions"]
    marque = aide["marques"][0]["id"]
    etude = next(e for e in aide["etudes"] if e["renforcable"])
    d["etudes"] = [{"type": etude["type"], "marche": etude["marche"], "renforce": True}]
    prix = round(aide["marques"][0]["prix_precedent"] * 1.1, 2)
    d["mix"][marque]["prix"] = prix

    r = f1.post("/api/v1/equipe/verifier", json={"decisions": d}, headers=H).json()
    assert r["ok"], r
    v = r["validation"]
    assert v["engagements"]["etude"] == pytest.approx(etude["prix"] * aide["facteur_renforce"], abs=0.01)
    assert sum(v["engagements"].values()) == pytest.approx(v["engagements_apres"], abs=0.01)
    assert v["coupes"] == [] and v["ecretages"] == []

    # Publicité démesurée : coupe exprimée en euros, cohérente avec les engagements.
    trop = json.loads(json.dumps(d))
    trop["mix"][marque]["pub"]["budget"] = 4 * aide["budget"]
    v2 = f1.post("/api/v1/equipe/verifier", json={"decisions": trop}, headers=H).json()["validation"]
    coupe = sum(x["montant"] for x in v2["coupes"])
    assert coupe == pytest.approx(v2["engagements_avant"] - v2["engagements_apres"], abs=0.01)
    assert v2["engagements_apres"] <= aide["budget"] + 0.01

    # Journal : les lignes incomplètes ou incohérentes sont écartées à l'enregistrement.
    journal = {"previsions": [
        {"indicateur": "ventes", "marque": marque, "valeur": 250000, "intervalle": [200000, 300000]},
        {"indicateur": "ventes", "marque": marque, "valeur": None},
        {"indicateur": "part_valeur", "marque": "F2-D-01", "valeur": 0.1},
        {"indicateur": "inconnu", "valeur": 3},
        {"indicateur": "contribution_nette", "marque": marque, "valeur": 1e7, "intervalle": [2, 1]},
    ]}
    assert f1.put("/api/v1/equipe/formulaire", json={"version": 0, "decisions": d, "journal": journal}, headers=H).status_code == 200
    assert f1.get("/api/v1/equipe/formulaire").json()["journal"] == {"previsions": [
        {"indicateur": "ventes", "marque": marque, "valeur": 250000.0, "intervalle": [200000.0, 300000.0]},
        {"indicateur": "contribution_nette", "valeur": 1e7},
    ]}

    # Clôture : le brouillon (non remis) est joué ; l'étude est livrée au rapport de la période 1.
    assert c.post("/api/v1/console/periode/cloturer", headers=H).status_code == 200
    assert c.post("/api/v1/console/periode/publier", headers=H).status_code == 200
    m = c.get("/api/v1/console/manifeste").json()
    assert m["decisions"]["1"]["F1"]["mix"][marque]["prix"] == prix
    assert m["journal"]["1"]["F1"]["previsions"][0]["valeur"] == 250000.0
    r1 = f1.get("/api/v1/equipe/rapports/1").json()
    assert r1["etudes"], "l'étude commandée doit être livrée"

    # Règles publiées pour la lecture des rapports : noms des entreprises, des marchés et des études.
    regles = f1.get("/api/v1/equipe/regles").json()
    assert sorted(regles["entreprises"]) == ["F1", "F2", "F3", "F4"]
    assert set(regles["marches"]) == set(aide["regles"]["marches"]) and etude["type"] in regles["etudes"]
    assert TestClient(c.app).get("/api/v1/equipe/regles").status_code == 401
