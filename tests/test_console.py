"""Console complète (Phase 3, incrément P4) : actions contrôlées par le moteur, variables internes, exports,
sauvegarde et restauration, flux d'événements serveur."""

import io
import json

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from acastrat.app.serveur import creer_app

from .test_serveur import H, _config, _console, _equipe, _session


@pytest.fixture
def serveur(tmp_path):
    with TestClient(creer_app(_config(tmp_path))) as c:
        yield c


def test_actions_de_console_controlees_et_appliquees(serveur):
    c = serveur
    _console(c)
    codes = _session(c, periodes=2)
    cat = c.get("/api/v1/console/catalogue").json()
    assert {e["code"] for e in cat["evenements"]} == {"EV-REG", "EV-GPU", "EV-FREE", "EV-MACRO", "EV-INCIDENT", "EV-COST", "EV-PRIX", "EV-CODEQ"}
    assert all(e["libelle"] and e["champs"] for e in cat["evenements"])

    # Refus par le moteur : préavis insuffisant, entreprise inconnue, type inconnu.
    r = c.post("/api/v1/console/actions", headers=H, json={"action": {"type": "evenement", "code": "EV-COST", "categorie": "medias",
                                                                     "variation": 0.15, "periode_effet": 1}})
    assert r.status_code == 422 and "préavis" in r.json()["detail"]
    r = c.post("/api/v1/console/actions", headers=H, json={"action": {"type": "pret", "entreprise": "F9", "montant": 1e6, "taux": 0.05, "duree": 2}})
    assert r.status_code == 422 and "F9" in r.json()["detail"]
    assert c.post("/api/v1/console/actions", headers=H, json={"action": {"type": "amnistie"}}).status_code == 400

    # Prêt à F1 et hausse des coûts médias annoncée pour la période 2 ; retrait d'une action.
    pret = {"type": "pret", "entreprise": "F1", "montant": 2_000_000, "taux": 0.08, "duree": 3}
    a = c.post("/api/v1/console/actions", headers=H, json={"action": pret}).json()
    assert a["actions"][0]["ok"] and a["actions"][0]["resultat"]["montant"] == 2_000_000
    c.post("/api/v1/console/actions", headers=H, json={"action": {"type": "evenement", "code": "EV-GPU"}})
    a = c.post("/api/v1/console/actions", headers=H, json={"action": {"type": "evenement", "code": "EV-COST", "categorie": "medias",
                                                                     "variation": 0.1}}).json()
    assert [x["action"].get("code") for x in a["actions"]] == [None, "EV-GPU", "EV-COST"]
    assert a["actions"][2]["resultat"]["periode_effet"] == 2  # préavis d'une période au-delà de ±5 %
    a = c.request("DELETE", "/api/v1/console/actions/1", headers=H).json()
    assert [x["action"].get("code") for x in a["actions"]] == [None, "EV-COST"]

    f1 = _equipe(c.app, codes["F1"])
    form1 = f1.get("/api/v1/equipe/formulaire").json()
    assert form1["prets"] == [{"montant": 2_000_000, "taux": 0.08, "duree": 3}]
    f4 = _equipe(c.app, codes["F4"])
    form4 = f4.get("/api/v1/equipe/formulaire").json()
    assert form4["prets"] == []
    assert form1["aide"]["budget"] == form4["aide"]["budget"] + 2_000_000  # le prêt est dans le budget affiché

    assert c.post("/api/v1/console/periode/cloturer", headers=H).status_code == 200
    assert c.post("/api/v1/console/actions", headers=H, json={"action": pret}).status_code == 423
    interne = c.get("/api/v1/console/interne/1").json()
    entreprises = {e["entreprise"]: e for e in interne["entreprises"]}
    assert (entreprises["F1"]["dette"], entreprises["F4"]["dette"]) == (2_000_000, 0)
    assert entreprises["F1"]["budget"] == entreprises["F4"]["budget"] + 2_000_000
    assert [e["code"] for e in interne["evenements"]] == ["EV-COST"]
    assert {s["segment"] for s in interne["segments"]} >= {"grand_public", "grands_comptes"}
    assert all(0 <= sum(s["parts"].values()) <= 1.000001 for s in interne["segments"])
    assert c.get("/api/v1/console/interne/2").status_code == 404

    # L'annonce figure dans le rapport publié des équipes ; la période 2 est jouée avec le prêt en cours.
    c.post("/api/v1/console/periode/publier", headers=H)
    r1 = f1.get("/api/v1/equipe/rapports/1").json()
    assert "EV-COST" in json.dumps(r1["actualites"], ensure_ascii=False)
    m = c.get("/api/v1/console/manifeste").json()
    assert m["console"]["1"][0]["type"] == "pret"


def test_exports_excel_et_manifeste(serveur):
    c = serveur
    _console(c)
    codes = _session(c, periodes=2)
    c.post("/api/v1/console/periode/cloturer", headers=H)
    r = c.get("/api/v1/console/export/partie.xlsx")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert len(load_workbook(io.BytesIO(r.content)).sheetnames) >= 4
    r = c.get("/api/v1/console/export/equipes/F2.xlsx")  # bot : rapport de la période simulée, réservé à la console
    assert r.status_code == 200 and load_workbook(io.BytesIO(r.content)).sheetnames
    assert c.get("/api/v1/console/export/equipes/F9.xlsx").status_code == 404
    m = json.loads(c.get("/api/v1/console/export/manifeste.json").content)
    assert m["periodes"] == 1

    # L'équipe n'exporte que ses rapports publiés (ici la période 0).
    f1 = _equipe(c.app, codes["F1"])
    r = f1.get("/api/v1/equipe/export.xlsx")
    assert r.status_code == 200 and "periode-00" in r.headers["content-disposition"]
    c.post("/api/v1/console/periode/publier", headers=H)
    assert "periode-01" in f1.get("/api/v1/equipe/export.xlsx").headers["content-disposition"]


def test_sauvegarde_et_restauration(tmp_path):
    with TestClient(creer_app(_config(tmp_path))) as c:
        _console(c)
        codes = _session(c, periodes=3)
        c.post("/api/v1/console/periode/cloturer", headers=H)
        c.post("/api/v1/console/periode/publier", headers=H)
        noms = [s["nom"] for s in c.get("/api/v1/console/sauvegardes").json()["sauvegardes"]]
        assert len(noms) == 1 and noms[0].endswith("periode-01.sqlite")  # sauvegarde automatique à la publication
        assert c.get(f"/api/v1/console/sauvegardes/{noms[0]}").content[:16] == b"SQLite format 3\x00"
        assert c.get("/api/v1/console/sauvegardes/..%2Fbase.sqlite").status_code == 404
        sauvegarde = c.get("/api/v1/console/sauvegarde").content
        empreinte_p1 = c.get("/api/v1/console/manifeste").json()["empreintes"]["1"]

        # La partie avance, puis on revient à la sauvegarde : période 2 ouverte, mêmes codes, même état.
        c.post("/api/v1/console/periode/cloturer", headers=H)
        c.post("/api/v1/console/periode/publier", headers=H)
        assert c.get("/api/v1/console/etat").json()["session"]["periode"] == 3
        assert c.post("/api/v1/console/restaurer", headers=H, content=b"pas une base").status_code == 400
        assert c.post("/api/v1/console/restaurer", content=sauvegarde).status_code == 403  # sans en-tête d'écriture
        etat = c.post("/api/v1/console/restaurer", headers=H, content=sauvegarde).json()
        assert (etat["session"]["periode"], etat["session"]["statut"]) == (2, "ouverte")
        assert {e["entreprise"]: e["code"] for e in etat["equipes"]} == codes
        assert c.get("/api/v1/console/acces").json()["connecte"]  # mot de passe et secret du poste conservés
        assert c.get("/api/v1/console/manifeste").json()["empreintes"]["1"] == empreinte_p1
        assert any("avant-restauration" in s["nom"] for s in c.get("/api/v1/console/sauvegardes").json()["sauvegardes"])

        # Les équipes reprennent avec leurs codes ; la période restaurée se rejoue normalement.
        f1 = _equipe(c.app, codes["F1"])
        assert f1.get("/api/v1/equipe/etat").json()["periode"] == 2
        assert c.post("/api/v1/console/periode/cloturer", headers=H).status_code == 200


def test_flux_d_evenements(serveur):
    c = serveur
    _console(c)
    codes = _session(c, periodes=2)
    f1 = _equipe(c.app, codes["F1"])
    anonyme = TestClient(c.app)
    assert anonyme.get("/api/v1/flux").status_code == 401
    svc = c.app.state.service

    # Une équipe ne reçoit que les changements de session et ceux de son propre brouillon.
    file_f1 = svc.abonner("F1")
    file_console = svc.abonner(None)
    svc.notifier("brouillon", "F4", version=1)
    svc.notifier("brouillon", "F1", version=2)
    svc.notifier("etat")
    assert [file_f1.get_nowait()["type"] for _ in range(file_f1.qsize())] == ["brouillon", "etat"]
    assert file_console.qsize() == 3
    svc.desabonner(file_f1)
    svc.desabonner(file_console)

    # Le flux HTTP transmet les messages au format SSE.
    form = f1.get("/api/v1/equipe/formulaire").json()
    with f1.stream("GET", "/api/v1/flux?limite=1") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        f1.put("/api/v1/equipe/formulaire", headers=H, json={"version": form["version"], "decisions": form["decisions"]})
        lignes = [x for x in r.iter_lines() if x.startswith("data:")]
    assert json.loads(lignes[0][5:]) == {"type": "brouillon", "entreprise": "F1", "version": form["version"] + 1}
