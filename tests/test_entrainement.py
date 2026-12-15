"""Période d'entraînement et classement projeté : « Recommencer la partie » remet la session au début de la période 1
avec les mêmes codes, et la partie rejouée est exactement celle qu'aurait donnée une session neuve."""

from fastapi.testclient import TestClient

from acastrat.app.serveur import creer_app

from .conftest import SCENARIO_TEST
from .test_serveur import PLACES, H, _config, _console, _equipe


def _creer(c, entrainement):
    r = c.post("/api/v1/console/sessions", headers=H, json={"nom": "Classe", "scenario": SCENARIO_TEST.name, "periodes": 2,
                                                            "graine": 11, "places": PLACES, "entrainement": entrainement})
    assert r.status_code == 200, r.text
    return {e["entreprise"]: e["code"] for e in r.json()["equipes"]}


def _jouer_periode(c):
    assert c.post("/api/v1/console/periode/cloturer", headers=H).status_code == 200
    assert c.post("/api/v1/console/periode/publier", headers=H).status_code == 200


def test_entrainement_puis_recommencer(tmp_path):
    with TestClient(creer_app(_config(tmp_path / "a"))) as c:
        _console(c)
        codes = _creer(c, entrainement=True)
        f1 = _equipe(c.app, codes["F1"])
        etat = f1.get("/api/v1/equipe/etat").json()
        assert etat["entrainement"] and etat["generation"] == 0

        # Entraînement : F1 change son prix, l'enseignant accorde un prêt, la période est jouée et publiée.
        form = f1.get("/api/v1/equipe/formulaire").json()
        prix_initial = form["decisions"]["mix"]["F1-D-01"]["prix"]
        form["decisions"]["mix"]["F1-D-01"]["prix"] = prix_initial * 1.2
        assert f1.put("/api/v1/equipe/formulaire", json={"version": 0, "decisions": form["decisions"]}, headers=H).status_code == 200
        pret = {"type": "pret", "entreprise": "F1", "montant": 1_000_000, "taux": 0.05, "duree": 2}
        assert c.post("/api/v1/console/actions", json={"action": pret}, headers=H).status_code == 200
        _jouer_periode(c)
        assert f1.get("/api/v1/equipe/rapports/1").status_code == 200
        cl = c.get("/api/v1/console/classement").json()
        assert cl["entrainement"] and [p["periode"] for p in cl["periodes"]] == [0, 1]
        assert {e["entreprise"] for e in cl["periodes"][1]["entreprises"]} == {"F1", "F2", "F3", "F4"}
        assert cl["humains"] == ["F1", "F4"] and cl["noms"]["F2"]

        # Recommencer : même équipes, mêmes codes, tout ce qui a été joué est effacé.
        e = c.post("/api/v1/console/recommencer", headers=H).json()
        s = e["session"]
        assert (s["periode"], s["publiee"], s["statut"], s["entrainement"], s["generation"]) == (1, 0, "ouverte", False, 1)
        assert {x["entreprise"]: x["code"] for x in e["equipes"]} == codes
        assert e["console"] == []
        etat = f1.get("/api/v1/equipe/etat").json()  # la connexion de l'équipe reste valable
        assert not etat["entrainement"] and etat["generation"] == 1 and etat["periode"] == 1
        assert f1.get("/api/v1/equipe/rapports").json() == {"periodes": [0]}
        assert f1.get("/api/v1/equipe/rapports/1").status_code == 404
        form = f1.get("/api/v1/equipe/formulaire").json()
        assert form["version"] == 0 and form["decisions"]["mix"]["F1-D-01"]["prix"] == prix_initial and form["prets"] == []
        assert [p["periode"] for p in c.get("/api/v1/console/classement").json()["periodes"]] == [0]
        assert any("avant-recommencer" in x["nom"] for x in c.get("/api/v1/console/sauvegardes").json()["sauvegardes"])

        # La vraie partie, jouée jusqu'au bout.
        _jouer_periode(c)
        _jouer_periode(c)
        rejouee = c.get("/api/v1/console/manifeste").json()["empreintes"]

    # Même partie dans une session neuve, sans entraînement : mêmes états, période par période.
    with TestClient(creer_app(_config(tmp_path / "b"))) as c:
        _console(c)
        _creer(c, entrainement=False)
        _jouer_periode(c)
        _jouer_periode(c)
        assert c.get("/api/v1/console/manifeste").json()["empreintes"] == rejouee


def test_recommencer_refuse_avant_le_debut(tmp_path):
    with TestClient(creer_app(_config(tmp_path))) as c:
        _console(c)
        _creer(c, entrainement=False)
        assert c.post("/api/v1/console/recommencer", headers=H).status_code == 409
        assert c.post("/api/v1/console/recommencer").status_code == 403  # sans en-tête d'écriture


def test_bot_a_un_niveau_interdit_refuse_proprement(tmp_path):
    # Le bot réactif n'existe qu'au niveau facile : la création est refusée avec un message lisible (pas une erreur 500)
    # et ne laisse aucune session à moitié créée ; la session suivante se crée normalement.
    with TestClient(creer_app(_config(tmp_path))) as c:
        _console(c)
        places = {**PLACES, "F2": "reactif:normal"}
        r = c.post("/api/v1/console/sessions", headers=H, json={"nom": "Classe", "scenario": SCENARIO_TEST.name, "periodes": 2, "places": places})
        assert r.status_code == 400 and "facile" in r.json()["detail"]
        assert c.get("/api/v1/console/etat").json()["session"] is None
        assert _creer(c, entrainement=False)
