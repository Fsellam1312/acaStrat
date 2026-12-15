"""Préparation de la salle (Phase 3, incrément P5) : adresses et QR code, appareils vus, test depuis un téléphone,
pare-feu de Windows (commandes simulées : aucun appel système réel)."""

import subprocess

import pytest
from fastapi.testclient import TestClient

from acastrat.app import salle
from acastrat.app.serveur import creer_app

from .test_serveur import H, _config, _console, _session


@pytest.fixture
def serveur(tmp_path):
    with TestClient(creer_app(_config(tmp_path))) as c:
        yield c


class Horloge:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def test_presence_compte_les_appareils_recents_par_equipe():
    h = Horloge()
    p = salle.Presence(horloge=h)
    p.vu("127.0.0.1", "F1")  # le poste de l'enseignant ne compte pas
    p.vu("192.168.1.10", "F1")
    p.vu("192.168.1.11", "F1")
    p.vu("192.168.1.12")
    p.vu("192.168.1.12", "F2")
    p.vu("192.168.1.12")  # une page sans cookie ne fait pas oublier l'équipe
    assert p.resume() == {"appareils": 3, "par_equipe": {"F1": 2, "F2": 1}, "vus_depuis_le_debut": 3, "flux_equipes": 0, "pings": []}
    h.t += salle.APPAREIL_RECENT + 1
    p.vu("192.168.1.10", "F1")
    r = p.resume(flux_equipes=4)
    assert (r["appareils"], r["par_equipe"], r["vus_depuis_le_debut"], r["flux_equipes"]) == (1, {"F1": 1}, 3, 4)


def test_ping_depuis_le_poste_ignore_et_appareil_decrit():
    h = Horloge()
    p = salle.Presence(horloge=h)
    assert not p.ping("127.0.0.1", "Mozilla/5.0 (Windows NT 10.0)")
    assert p.ping("10.0.0.7", "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)")
    h.t += 4
    assert p.resume()["pings"] == [{"ip": "10.0.0.7", "appareil": "iPhone", "il_y_a": 4}]
    assert salle.decrire_agent("Mozilla/5.0 (Linux; Android 14)") == "Android"


def test_adresses_et_qr():
    assert salle.nature_adresse("192.168.1.20") == "locale"
    assert salle.nature_adresse("169.254.3.4") == "auto"
    assert salle.nature_adresse("8.8.8.8") == "publique"
    assert all(not a.startswith("127.") for a in salle.adresses_locales())
    svg = salle.qr_svg("http://192.168.1.20:8000/")
    assert svg.startswith("<svg") and "path" in svg


def faux_netsh(existe: bool, journal: list):
    def executer(commande):
        journal.append(list(commande))
        if commande[0] == "netsh":
            sortie = f"Nom de la règle : {salle.nom_regle(8000)}\n" if existe else "Aucune règle ne correspond aux critères spécifiés.\n"
            return subprocess.CompletedProcess(commande, 0 if existe else 1, sortie, "")
        return subprocess.CompletedProcess(commande, 0, "", "")
    return executer


def test_pare_feu_hors_windows_non_applicable():
    journal: list = []
    assert salle.etat_pare_feu(8000, "Linux", faux_netsh(False, journal)) == {
        "systeme": "Linux", "applicable": False, "nom": "acaStrat (port TCP 8000)", "regle": None}
    assert "message" in salle.creer_regle(8000, "Darwin", faux_netsh(False, journal))
    assert journal == []  # aucune commande lancée


def test_pare_feu_windows_lecture_et_creation():
    journal: list = []
    assert salle.etat_pare_feu(8000, "Windows", faux_netsh(True, journal))["regle"] is True
    assert salle.etat_pare_feu(8000, "Windows", faux_netsh(False, journal))["regle"] is False
    journal.clear()
    etat = salle.creer_regle(8000, "Windows", faux_netsh(False, journal))  # invite refusée : la règle manque toujours
    assert etat["regle"] is False and "message" in etat
    eleve = journal[0]
    assert eleve[0] == "powershell" and "-Verb RunAs" in eleve[-1]
    assert "localport=8000" in eleve[-1] and "profile=any" in eleve[-1] and "dir=in" in eleve[-1]
    assert journal[1] == salle.commande_lire_regle(8000)

    def panne(commande):
        raise FileNotFoundError("netsh")
    assert salle.etat_pare_feu(8000, "Windows", panne)["regle"] is None


def test_routes_de_la_salle(serveur):
    c = serveur
    assert c.get("/api/v1/console/salle").status_code == 401
    _console(c)
    codes = _session(c, periodes=2)
    etat = c.get("/api/v1/console/salle").json()
    assert set(etat) == {"port", "adresses", "test", "presence", "pare_feu"}
    assert all(a["qr"].startswith("<svg") and a["url"].endswith(f":{etat['port']}/") for a in etat["adresses"])
    assert etat["presence"]["appareils"] == 0

    # Un téléphone ouvre la page de test, puis une équipe se connecte depuis un ordinateur portable.
    telephone = TestClient(c.app, client=("192.168.1.31", 50001))
    page = telephone.get("/test", headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14)"})
    assert page.status_code == 200 and "atteint le serveur" in page.text and "192.168.1.31" in page.text
    assert telephone.get("/api/v1/console/salle").status_code == 403  # console : poste de l'enseignant seulement
    portable = TestClient(c.app, client=("192.168.1.32", 50002))
    assert portable.post("/api/v1/equipe/connexion", headers=H, json={"code": codes["F1"]}).status_code == 200
    assert portable.get("/api/v1/equipe/etat").status_code == 200
    presence = c.get("/api/v1/console/salle").json()["presence"]
    assert presence["appareils"] == 2 and presence["par_equipe"] == {"F1": 1}
    assert [(p["ip"], p["appareil"]) for p in presence["pings"]] == [("192.168.1.31", "Android")]

    # Pare-feu : création simulée (aucune commande réelle n'est lancée).
    c.app.state.creer_regle = lambda port: {"systeme": "Windows", "applicable": True, "nom": salle.nom_regle(port), "regle": True}
    assert c.post("/api/v1/console/salle/pare-feu").status_code == 403  # en-tête d'écriture exigé
    assert c.post("/api/v1/console/salle/pare-feu", headers=H).json()["pare_feu"]["regle"] is True
