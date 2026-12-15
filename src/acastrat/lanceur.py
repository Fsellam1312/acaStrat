"""Lanceur du poste de l'enseignant (`acaStrat.exe` sous Windows, `acastrat-lanceur` ailleurs).

Démarre le serveur sur un port libre, ouvre la console dans le navigateur et reste ouvert dans une fenêtre de texte :
fermer la fenêtre arrête le serveur, la partie est enregistrée au fil de l'eau (SQLite) et reprend au lancement suivant.
La préparation de la salle (adresse, QR code, pare-feu, test du réseau) se fait dans l'onglet « Salle et réseau ».

`--verifier` joue une période complète sans navigateur puis s'arrête (contrôle de l'exécutable après sa construction).
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

from . import __version__

PORT_DEFAUT = 8000
PORTS_ESSAYES = 20
DELAI_DEMARRAGE = 60.0


def fige() -> bool:
    """Vrai dans l'exécutable construit par PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def dossier_ressources() -> Path:
    """Dossier qui contient `scenarios/` et `docs/07-registre-parametres.yaml` (embarqués dans l'exécutable)."""
    if fige():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[2]


def dossier_donnees_par_defaut() -> Path:
    """Exécutable : « Documents\\acaStrat » (facile à retrouver pour copier une sauvegarde) ; sinon `donnees/`."""
    if fige():
        documents = Path.home() / "Documents"
        return (documents if documents.is_dir() else Path.home()) / "acaStrat"
    return Path("donnees")


def port_libre(depart: int, essais: int = PORTS_ESSAYES, hote: str = "0.0.0.0") -> int:
    """Premier port libre à partir de `depart` (un autre logiciel peut occuper le port habituel)."""
    for port in range(depart, depart + essais):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if os.name != "nt":  # comme uvicorn ; sous Windows, SO_REUSEADDR autoriserait un port déjà pris
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((hote, port))
            except OSError:
                continue
            return port
    raise SystemExit(f"Aucun port libre entre {depart} et {depart + essais - 1} : fermez l'application qui les occupe.")


def attendre(url: str, delai: float = DELAI_DEMARRAGE) -> bool:
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return True
        except OSError:
            time.sleep(0.2)
    return False


def _sortie_lisible() -> None:
    """Accents et symboles lisibles même quand la sortie est redirigée vers un fichier (page de code Windows)."""
    for flux in (sys.stdout, sys.stderr):
        if flux is not None and hasattr(flux, "reconfigure"):
            try:
                flux.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def analyser(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="acaStrat", description="Lance le serveur de partie acaStrat sur ce poste.")
    p.add_argument("--port", type=int, default=PORT_DEFAUT, help=f"port souhaité (défaut {PORT_DEFAUT} ; le suivant libre sinon)")
    p.add_argument("--donnees", type=Path, help="dossier de la base de données et des sauvegardes")
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir la console dans le navigateur")
    p.add_argument("--verifier", action="store_true", help="jouer une période sans navigateur, puis s'arrêter (contrôle)")
    p.add_argument("--version", action="version", version=f"acaStrat {__version__}")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    multiprocessing.freeze_support()  # processus de calcul (« spawn ») dans l'exécutable
    _sortie_lisible()
    debut = time.monotonic()
    args = analyser(argv)

    import uvicorn

    from .app.salle import adresses_locales
    from .app.serveur import Config, creer_app

    ressources = dossier_ressources()
    donnees = args.donnees or dossier_donnees_par_defaut()
    if args.verifier and args.donnees is None:
        import tempfile

        donnees = Path(tempfile.mkdtemp(prefix="acastrat-verification-"))
    donnees.mkdir(parents=True, exist_ok=True)
    port = port_libre(args.port)
    config = Config(base=donnees / "acastrat.sqlite", scenarios=ressources / "scenarios",
                    registre=ressources / "docs" / "07-registre-parametres.yaml")
    serveur = uvicorn.Server(uvicorn.Config(creer_app(config), host="0.0.0.0", port=port, log_level="warning"))
    console = f"http://127.0.0.1:{port}/console"

    if args.verifier:
        return verifier(serveur, port, debut)

    print(f"acaStrat {__version__} — serveur de partie")
    print(f"Données et sauvegardes : {donnees.resolve()}")
    if port != args.port:
        print(f"Le port {args.port} est occupé : le port {port} est utilisé.")
    print(f"Console de l'enseignant : {console}")
    for a in adresses_locales():
        print(f"Adresse à donner aux équipes : http://{a}:{port}/")
    print("Préparez la salle dans l'onglet « Salle et réseau » de la console (QR code, pare-feu, test du réseau).")
    print("Laissez cette fenêtre ouverte pendant la partie. Pour arrêter : fermez-la ou appuyez sur Ctrl+C.")
    print("La partie est enregistrée en continu et reprend au prochain lancement.")

    def ouvrir() -> None:
        if attendre(f"http://127.0.0.1:{port}/ping"):
            print(f"Serveur prêt en {time.monotonic() - debut:.1f} s.")
            if not args.sans_navigateur:
                webbrowser.open(console)

    threading.Thread(target=ouvrir, daemon=True).start()
    serveur.run()
    print("Serveur arrêté.")
    return 0


# -- contrôle de l'exécutable ----------------------------------------------------------------------
def _requete(url: str, methode: str = "GET", corps: Any = None, cookies: dict[str, str] | None = None,
             delai: float = 120) -> tuple[int, Any, dict[str, str]]:
    donnees = None if corps is None else json.dumps(corps).encode()
    entetes = {"X-Acastrat": "1"}
    if corps is not None:
        entetes["Content-Type"] = "application/json"
    if cookies:
        entetes["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
    requete = urllib.request.Request(url, data=donnees, method=methode, headers=entetes)
    try:
        with urllib.request.urlopen(requete, timeout=delai) as r:
            brut = r.read()
            recus = {}
            for entete in r.headers.get_all("Set-Cookie") or []:
                nom, _, reste = entete.partition("=")
                recus[nom.strip()] = reste.split(";", 1)[0]
            type_ = r.headers.get("Content-Type", "")
            return r.status, (json.loads(brut) if "json" in type_ else brut), recus
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace"), {}


def scenario_de_controle(scenarios: list[str]) -> str:
    return next((s for s in scenarios if s.startswith("classe")), scenarios[0])


def verifier(serveur: Any, port: int, debut: float) -> int:
    """Une période complète : mot de passe, session (une équipe, des bots), décisions, calcul en processus séparé,
    publication, rapports et exports. Code de sortie 0 si tout passe."""
    fil = threading.Thread(target=serveur.run, daemon=True)
    fil.start()
    base = f"http://127.0.0.1:{port}"
    etapes: list[str] = []

    def etape(nom: str, ok: bool, detail: Any = "") -> None:
        etapes.append(nom)
        print(f"[{'ok' if ok else 'ÉCHEC'}] {nom} {detail}".rstrip(), flush=True)
        if not ok:
            raise RuntimeError(nom)

    code = 1
    try:
        etape("serveur prêt", attendre(f"{base}/ping"), f"({time.monotonic() - debut:.1f} s)")
        statut, page, _ = _requete(f"{base}/console")
        script = page.split(b'src="', 1)[1].split(b'"', 1)[0].decode() if b'src="' in page else ""
        statut_js, _, _ = _requete(f"{base}{script}") if script else (0, None, {})
        etape("interface servie", statut == 200 and b'id="racine"' in page and statut_js == 200)
        statut, _, cookies = _requete(f"{base}/api/v1/console/mot-de-passe", "POST", {"mot_de_passe": "verification"})
        etape("mot de passe de la console", statut == 200)
        statut, etat, _ = _requete(f"{base}/api/v1/console/etat", cookies=cookies)
        scenario = scenario_de_controle(etat["scenarios"])
        statut, detail, _ = _requete(f"{base}/api/v1/console/scenarios/{scenario}", cookies=cookies)
        etape("scénario chargé", statut == 200, scenario)
        entreprises = [e["id"] for e in detail["entreprises"]]
        places = {f: ("humain" if i == 0 else "volume:normal") for i, f in enumerate(entreprises)}
        statut, session, _ = _requete(f"{base}/api/v1/console/sessions", "POST",
                                      {"nom": "Vérification", "scenario": scenario, "periodes": 2, "graine": 1, "places": places},
                                      cookies=cookies)
        etape("session créée", statut == 200, f"({len(places)} entreprises)")
        code_equipe = session["equipes"][0]["code"]
        statut, _, equipe = _requete(f"{base}/api/v1/equipe/connexion", "POST", {"code": code_equipe, "pseudo": "contrôle"})
        etape("connexion d'une équipe", statut == 200)
        statut, formulaire, _ = _requete(f"{base}/api/v1/equipe/formulaire", cookies=equipe)
        statut, verification, _ = _requete(f"{base}/api/v1/equipe/verifier", "POST", {"decisions": formulaire["decisions"]}, equipe)
        etape("contrôle des décisions (processus de calcul)", statut == 200 and verification.get("ok"))
        t0 = time.monotonic()
        statut, _, _ = _requete(f"{base}/api/v1/console/periode/cloturer", "POST", {}, cookies, delai=300)
        etape("simulation de la période 1", statut == 200, f"({time.monotonic() - t0:.1f} s)")
        statut, _, _ = _requete(f"{base}/api/v1/console/periode/publier", "POST", {}, cookies)
        etape("publication", statut == 200)
        statut, rapports, _ = _requete(f"{base}/api/v1/equipe/rapports/1", cookies=equipe)
        etape("rapport de l'équipe", statut == 200 and bool(rapports))
        statut, classeur, _ = _requete(f"{base}/api/v1/console/export/partie.xlsx", cookies=cookies)
        etape("export Excel", statut == 200 and classeur[:2] == b"PK")
        statut, manifeste, _ = _requete(f"{base}/api/v1/console/export/manifeste.json", cookies=cookies)
        if isinstance(manifeste, bytes):
            manifeste = json.loads(manifeste)
        empreinte = manifeste["empreintes"]["1"]
        etape("empreinte de la période 1", statut == 200 and bool(empreinte), f"EMPREINTE={empreinte}")
        statut, salle, _ = _requete(f"{base}/api/v1/console/salle", cookies=cookies)
        etape("onglet Salle (QR code)", statut == 200 and all(a["qr"].startswith("<svg") for a in salle["adresses"]),
              f"(pare-feu : {salle['pare_feu']})")
        code = 0
    except Exception as exc:  # noqa: BLE001 - tout échec du contrôle doit donner un code de sortie non nul
        print(f"Contrôle interrompu : {exc!r}", flush=True)
    finally:
        serveur.should_exit = True
        fil.join(timeout=30)
    print(f"Contrôle {'réussi' if code == 0 else 'échoué'} : {len(etapes)} étapes, {time.monotonic() - debut:.1f} s.", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
