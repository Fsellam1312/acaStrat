"""Préparation de la salle : adresses et QR code, appareils vus, test depuis un téléphone, pare-feu de Windows.

Rien ici ne touche au moteur. Le pare-feu n'est consulté ou modifié que sous Windows, et seulement à la demande de la
console (poste de l'enseignant) : la création de la règle passe par l'invite d'élévation de Windows.
"""

from __future__ import annotations

import ipaddress
import platform
import socket
import subprocess
import time
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import segno

APPAREIL_RECENT = 120.0  # secondes : un appareil vu depuis moins longtemps compte comme connecté
PINGS_GARDES = 20
LOCAUX = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})


# -- adresses ------------------------------------------------------------------------------------
def adresse_principale() -> str | None:
    """Adresse de l'interface qui sort vers le réseau (aucune donnée envoyée)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return None


def adresses_locales() -> list[str]:
    """Adresses IPv4 du poste sur le réseau local, l'adresse principale en tête."""
    adresses: set[str] = set()
    principale = adresse_principale()
    if principale:
        adresses.add(principale)
    try:
        adresses |= {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        pass
    adresses = {a for a in adresses if not a.startswith("127.")}
    return sorted(adresses, key=lambda a: (a != principale, ipaddress.ip_address(a).is_link_local, a))


def nature_adresse(a: str) -> str:
    """« locale » (réseau privé), « auto » (169.254 : pas de réponse DHCP) ou « publique »."""
    ip = ipaddress.ip_address(a)
    if ip.is_link_local:
        return "auto"
    return "locale" if ip.is_private else "publique"


def qr_svg(texte: str) -> str:
    """QR code en SVG (correction d'erreur moyenne : lisible projeté, même un peu flou)."""
    return segno.make(texte, error="m", micro=False).svg_inline(scale=8, border=2, dark="#0f172a", light="#ffffff", omitsize=True)


# -- présence ------------------------------------------------------------------------------------
@dataclass
class Presence:
    """Appareils vus par le serveur (adresse IP, équipe éventuelle) et tests de connexion depuis un téléphone."""

    horloge: Callable[[], float] = time.monotonic
    appareils: dict[str, dict[str, Any]] = field(default_factory=dict)
    pings: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=PINGS_GARDES))

    def vu(self, ip: str, entreprise: str | None = None) -> None:
        if ip in LOCAUX:
            return
        a = self.appareils.setdefault(ip, {"entreprise": None})
        a["vu"] = self.horloge()
        if entreprise:
            a["entreprise"] = entreprise

    def ping(self, ip: str, agent: str = "") -> bool:
        """Enregistre un test ; renvoie False pour un test fait depuis le poste lui-même (il ne prouve rien)."""
        if ip in LOCAUX:
            return False
        self.vu(ip)
        self.pings.appendleft({"ip": ip, "appareil": decrire_agent(agent), "t": self.horloge()})
        return True

    def resume(self, flux_equipes: int = 0) -> dict[str, Any]:
        maintenant = self.horloge()
        recents = [(ip, a) for ip, a in self.appareils.items() if maintenant - a["vu"] <= APPAREIL_RECENT]
        par_equipe: dict[str, int] = {}
        for _, a in recents:
            if a["entreprise"]:
                par_equipe[a["entreprise"]] = par_equipe.get(a["entreprise"], 0) + 1
        return {
            "appareils": len(recents),
            "par_equipe": dict(sorted(par_equipe.items())),
            "vus_depuis_le_debut": len(self.appareils),
            "flux_equipes": flux_equipes,
            "pings": [{"ip": p["ip"], "appareil": p["appareil"], "il_y_a": round(maintenant - p["t"])} for p in self.pings],
        }


def decrire_agent(agent: str) -> str:
    """Type d'appareil lisible à partir de l'en-tête User-Agent (aucune donnée gardée au-delà)."""
    a = agent.lower()
    for motif, nom in (("iphone", "iPhone"), ("ipad", "iPad"), ("android", "Android"), ("windows", "Windows"),
                       ("macintosh", "Mac"), ("cros", "Chromebook"), ("linux", "Linux")):
        if motif in a:
            return nom
    return "appareil"


# -- pare-feu de Windows -----------------------------------------------------------------------------
def nom_regle(port: int) -> str:
    return f"acaStrat (port TCP {port})"


def commande_lire_regle(port: int) -> list[str]:
    return ["netsh", "advfirewall", "firewall", "show", "rule", f"name={nom_regle(port)}"]


def arguments_regle(port: int) -> str:
    """Arguments de `netsh` qui autorisent les connexions entrantes sur le port, quel que soit le profil du réseau
    (un Wi-Fi d'établissement est souvent classé « public » par Windows)."""
    return (f'advfirewall firewall add rule name="{nom_regle(port)}" dir=in action=allow protocol=TCP '
            f"localport={port} profile=any")


def commande_creer_regle(port: int) -> list[str]:
    """Lance `netsh` avec élévation : Windows affiche son invite de contrôle de compte."""
    arguments = arguments_regle(port).replace("'", "''")
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command",
            f"Start-Process -FilePath netsh -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '{arguments}'"]


Executer = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


def _executer(commande: Sequence[str]) -> subprocess.CompletedProcess[str]:
    options: dict[str, Any] = {}
    if platform.system() == "Windows":
        options["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(list(commande), capture_output=True, text=True, timeout=120, check=False, **options)


def etat_pare_feu(port: int, systeme: str | None = None, executer: Executer = _executer) -> dict[str, Any]:
    """`applicable` : Windows seulement ; `regle` : True, False, ou None si l'état n'a pas pu être lu."""
    systeme = systeme or platform.system()
    etat: dict[str, Any] = {"systeme": systeme, "applicable": systeme == "Windows", "nom": nom_regle(port), "regle": None}
    if not etat["applicable"]:
        return etat
    try:
        r = executer(commande_lire_regle(port))
    except (OSError, subprocess.SubprocessError):
        return etat
    # netsh renvoie 0 et décrit la règle si elle existe, 1 sinon (message traduit selon la langue de Windows)
    etat["regle"] = r.returncode == 0 and nom_regle(port) in r.stdout
    return etat


def creer_regle(port: int, systeme: str | None = None, executer: Executer = _executer) -> dict[str, Any]:
    """Demande la création de la règle (invite d'élévation), puis relit l'état."""
    systeme = systeme or platform.system()
    if systeme != "Windows":
        return {**etat_pare_feu(port, systeme, executer), "message": "pare-feu à régler à la main hors de Windows"}
    try:
        executer(commande_creer_regle(port))
    except (OSError, subprocess.SubprocessError) as exc:
        return {**etat_pare_feu(port, systeme, executer), "message": f"création impossible : {exc}"}
    etat = etat_pare_feu(port, systeme, executer)
    if not etat["regle"]:
        etat["message"] = "la règle n'a pas été créée (invite refusée ou droits insuffisants)"
    return etat
