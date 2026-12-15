"""Jalon PP2 : partie à blanc scriptée (charge, coupures, arrêt brutal), sur ce poste.

Lance le vrai serveur (`acastrat-lanceur`, processus de calcul compris), puis :
1. charge : N clients répartis entre les équipes, chacun avec son flux temps réel ouvert ; ils saisissent comme
   le formulaire (enregistrement puis contrôle par le serveur), et relisent le formulaire à chaque notification ;
2. clôture de la période sous charge, publication, lecture des rapports par tous les clients ;
3. coupure du Wi-Fi : tous les flux tombent d'un coup puis se reconnectent (aucun abonné perdu ni en trop) ;
4. arrêt brutal du serveur pendant un calcul (SIGKILL), redémarrage : la période repasse « ouverte », les brouillons
   sont intacts et le nouveau calcul donne la même empreinte qu'une partie témoin sans incident.

Usage : uv run python tools/pp2/charge.py [--clients 30] [--duree 90] [--rapport docs/pp2/rapport-charge.md]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx

H = {"X-Acastrat": "1"}
SCENARIO = "classe-depart-identique.yaml"
RACINE = Path(__file__).resolve().parents[2]


# -- serveur ---------------------------------------------------------------------------------------
class Serveur:
    def __init__(self, donnees: Path, port: int) -> None:
        self.donnees, self.port, self.proc = donnees, port, None
        self.url = f"http://127.0.0.1:{port}"

    def demarrer(self) -> float:
        debut = time.monotonic()
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "acastrat.lanceur", "--sans-navigateur", "--port", str(self.port), "--donnees", str(self.donnees)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        while time.monotonic() - debut < 60:
            try:
                if httpx.get(f"{self.url}/ping", timeout=1).status_code == 200:
                    return time.monotonic() - debut
            except httpx.HTTPError:
                time.sleep(0.1)
        raise RuntimeError("le serveur ne démarre pas")

    def tuer(self) -> None:
        """Arrêt brutal du serveur et de son processus de calcul (comme une coupure de courant)."""
        os.killpg(self.proc.pid, signal.SIGKILL)
        self.proc.wait()

    def arreter(self) -> None:
        if self.proc and self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.tuer()

    def memoire(self) -> float:
        """Mémoire résidente du serveur et de ses processus enfants, en Mo (Linux)."""
        total = 0
        pids = [self.proc.pid]
        try:
            enfants = subprocess.run(["pgrep", "-g", str(self.proc.pid)], capture_output=True, text=True, check=False).stdout.split()
            pids = sorted({*pids, *map(int, enfants)})
        except OSError:
            pass
        for pid in pids:
            try:
                for ligne in Path(f"/proc/{pid}/status").read_text().splitlines():
                    if ligne.startswith("VmRSS:"):
                        total += int(ligne.split()[1])
            except OSError:
                continue
        return total / 1024


# -- mesures -----------------------------------------------------------------------------------------
class Mesures:
    def __init__(self) -> None:
        self.durees: dict[str, list[float]] = defaultdict(list)
        self.erreurs: dict[str, int] = defaultdict(int)

    async def appel(self, client: httpx.AsyncClient, nom: str, methode: str, url: str, **kw: Any) -> httpx.Response | None:
        debut = time.perf_counter()
        try:
            r = await client.request(methode, url, timeout=120, **kw)
        except httpx.HTTPError as exc:
            self.erreurs[f"{nom} : {type(exc).__name__}"] += 1
            return None
        self.durees[nom].append((time.perf_counter() - debut) * 1000)
        if r.status_code >= 400 and not (nom == "enregistrer" and r.status_code == 409):
            self.erreurs[f"{nom} : HTTP {r.status_code}"] += 1
        return r

    def tableau(self) -> list[dict[str, Any]]:
        lignes = []
        for nom, d in sorted(self.durees.items()):
            d = sorted(d)
            lignes.append({"requete": nom, "n": len(d), "p50": statistics.median(d), "p95": d[int(0.95 * (len(d) - 1))], "max": d[-1]})
        return lignes


# -- clients -----------------------------------------------------------------------------------------
async def console(url: str) -> httpx.AsyncClient:
    c = httpx.AsyncClient(base_url=url, headers=H)
    r = await c.post("/api/v1/console/mot-de-passe", json={"mot_de_passe": "repetition"})
    if r.status_code != 200:
        r = await c.post("/api/v1/console/connexion", json={"mot_de_passe": "repetition"})
    r.raise_for_status()
    return c


async def flux(client: httpx.AsyncClient, recus: asyncio.Queue, arret: asyncio.Event) -> None:
    """Flux temps réel d'un client ; se reconnecte comme un navigateur (EventSource) tant que `arret` n'est pas levé."""
    while not arret.is_set():
        try:
            async with client.stream("GET", "/api/v1/flux", timeout=httpx.Timeout(None, connect=5)) as r:
                async for ligne in r.aiter_lines():
                    if ligne.startswith("data: "):
                        await recus.put(json.loads(ligne[6:]))
                    if arret.is_set():
                        return
        except httpx.HTTPError:  # connexion perdue : on réessaie (l'annulation de la tâche, elle, l'arrête)
            if arret.is_set():
                return
        await asyncio.sleep(1 + random.random())


async def etudiant(url: str, code: str, mesures: Mesures, fin: float, rythme: float, graine: int) -> dict[str, Any]:
    """Un étudiant : connexion, flux ouvert, saisies espacées (enregistrement puis contrôle), relecture sur notification."""
    hasard = random.Random(graine)
    c = httpx.AsyncClient(base_url=url, headers=H)
    bilan = {"enregistrements": 0, "conflits": 0, "notifications": 0}
    r = await mesures.appel(c, "connexion", "POST", "/api/v1/equipe/connexion", json={"code": code, "pseudo": f"e{graine}"})
    if r is None or r.status_code != 200:
        await c.aclose()
        return bilan
    recus: asyncio.Queue = asyncio.Queue()
    arret = asyncio.Event()
    tache_flux = asyncio.create_task(flux(c, recus, arret))
    r = await mesures.appel(c, "formulaire", "GET", "/api/v1/equipe/formulaire")
    form = r.json() if r is not None and r.status_code == 200 else None
    prochaine_saisie = time.monotonic() + hasard.uniform(0, rythme)
    while time.monotonic() < fin and form is not None:
        try:
            message = await asyncio.wait_for(recus.get(), timeout=max(0.05, min(prochaine_saisie, fin) - time.monotonic()))
            bilan["notifications"] += 1
            if message.get("type") == "brouillon":
                r = await mesures.appel(c, "formulaire", "GET", "/api/v1/equipe/formulaire")
                if r is not None and r.status_code == 200:
                    form = r.json()
            continue
        except TimeoutError:
            pass
        if time.monotonic() >= fin:
            break
        # une saisie : prix d'une marque modifié de quelques euros, comme un étudiant qui tâtonne
        d = form["decisions"]
        marque = hasard.choice(list(d["mix"]))
        precedent = next(m["prix_precedent"] for m in form["aide"]["marques"] if m["id"] == marque)
        d["mix"][marque]["prix"] = round(precedent * hasard.uniform(0.9, 1.1))
        r = await mesures.appel(c, "enregistrer", "PUT", "/api/v1/equipe/formulaire",
                                json={"version": form["version"], "decisions": d, "journal": form.get("journal")})
        if r is not None and r.status_code == 200:
            form["version"] = r.json()["version"]
            bilan["enregistrements"] += 1
            await mesures.appel(c, "verifier", "POST", "/api/v1/equipe/verifier", json={"decisions": d})
        elif r is not None and r.status_code == 409:
            bilan["conflits"] += 1
            r = await mesures.appel(c, "formulaire", "GET", "/api/v1/equipe/formulaire")
            if r is not None and r.status_code == 200:
                form = r.json()
        prochaine_saisie = time.monotonic() + hasard.expovariate(1 / rythme)
    arret.set()
    tache_flux.cancel()
    await asyncio.gather(tache_flux, return_exceptions=True)
    await mesures.appel(c, "etat", "GET", "/api/v1/equipe/etat")
    await c.aclose()
    return bilan


async def creer_session(prof: httpx.AsyncClient, graine: int, periodes: int = 3) -> dict[str, str]:
    detail = (await prof.get(f"/api/v1/console/scenarios/{SCENARIO}")).json()
    places = {e["id"]: "humain" for e in detail["entreprises"]}
    r = await prof.post("/api/v1/console/sessions", json={"nom": "Répétition PP2", "scenario": SCENARIO, "periodes": periodes,
                                                           "graine": graine, "places": places})
    r.raise_for_status()
    return {e["entreprise"]: e["code"] for e in r.json()["equipes"]}


async def flux_equipes(prof: httpx.AsyncClient) -> int:
    return (await prof.get("/api/v1/console/salle")).json()["presence"]["flux_equipes"]


async def empreinte(prof: httpx.AsyncClient, t: int) -> str:
    return (await prof.get("/api/v1/console/export/manifeste.json")).json()["empreintes"][str(t)]


# -- scénario de la répétition ----------------------------------------------------------------------
async def repetition(args: argparse.Namespace) -> dict[str, Any]:
    resultats: dict[str, Any] = {"clients": args.clients, "duree": args.duree}
    with tempfile.TemporaryDirectory(prefix="acastrat-pp2-") as tmp:
        serveur = Serveur(Path(tmp) / "partie", args.port)
        resultats["demarrage_s"] = serveur.demarrer()
        try:
            prof = await console(serveur.url)
            codes = await creer_session(prof, graine=args.graine)
            equipes = sorted(codes)
            mesures = Mesures()

            # 1. Charge
            fin = time.monotonic() + args.duree
            memoire: list[float] = []

            async def sonde() -> None:
                while time.monotonic() < fin:
                    memoire.append(serveur.memoire())
                    await asyncio.sleep(2)

            sondage = asyncio.create_task(sonde())
            await asyncio.sleep(0)
            taches = [etudiant(serveur.url, codes[equipes[i % len(equipes)]], mesures, fin, args.rythme, i) for i in range(args.clients)]
            # tous les flux ouverts pendant la saisie : on les compte à mi-parcours
            compte = asyncio.create_task(asyncio.sleep(args.duree / 2))
            bilans_t = asyncio.gather(*taches)
            await compte
            resultats["flux_ouverts_mi_parcours"] = await flux_equipes(prof)
            bilans = await bilans_t
            await sondage
            resultats["bilans"] = {k: sum(b[k] for b in bilans) for k in ("enregistrements", "conflits", "notifications")}
            resultats["memoire_max_mo"] = max(memoire) if memoire else None

            # 2. Clôture sous charge (des clients relisent pendant le calcul), publication, lecture des rapports
            lecteurs = [httpx.AsyncClient(base_url=serveur.url, headers=H) for _ in range(args.clients)]
            for i, c in enumerate(lecteurs):
                await c.post("/api/v1/equipe/connexion", json={"code": codes[equipes[i % len(equipes)]]})

            async def lire_pendant(arret: asyncio.Event) -> None:
                while not arret.is_set():
                    await asyncio.gather(*(mesures.appel(c, "etat pendant le calcul", "GET", "/api/v1/equipe/etat") for c in lecteurs))
                    await asyncio.sleep(1)

            arret = asyncio.Event()
            lecture = asyncio.create_task(lire_pendant(arret))
            t0 = time.monotonic()
            r = await prof.post("/api/v1/console/periode/cloturer", timeout=300)
            resultats["cloture_s"] = time.monotonic() - t0
            resultats["cloture_ok"] = r.status_code == 200
            arret.set()
            await lecture
            resultats["memoire_apres_calcul_mo"] = serveur.memoire()
            (await prof.post("/api/v1/console/periode/publier")).raise_for_status()
            t0 = time.monotonic()
            await asyncio.gather(*(mesures.appel(c, "rapports", "GET", "/api/v1/equipe/rapports/1") for c in lecteurs))
            resultats["lecture_rapports_s"] = time.monotonic() - t0

            # 3. Coupure du Wi-Fi : 30 flux ouverts, coupés d'un coup, puis rouverts
            arret_flux = asyncio.Event()
            files = [asyncio.Queue() for _ in lecteurs]
            ouverts = [asyncio.create_task(flux(c, f, arret_flux)) for c, f in zip(lecteurs, files, strict=True)]
            await asyncio.sleep(2)
            avant = await flux_equipes(prof)
            for t in ouverts:
                t.cancel()
            await asyncio.gather(*ouverts, return_exceptions=True)
            for c in lecteurs:
                await c.aclose()
            await asyncio.sleep(1)
            # le serveur détecte les déconnexions au plus tard au maintien suivant du flux (15 s)
            delai = time.monotonic()
            while await flux_equipes(prof) > 0 and time.monotonic() - delai < 40:
                await asyncio.sleep(1)
            apres_coupure = await flux_equipes(prof)
            lecteurs = [httpx.AsyncClient(base_url=serveur.url, headers=H) for _ in range(args.clients)]
            for i, c in enumerate(lecteurs):
                await c.post("/api/v1/equipe/connexion", json={"code": codes[equipes[i % len(equipes)]]})
            arret_flux = asyncio.Event()
            ouverts = [asyncio.create_task(flux(c, asyncio.Queue(), arret_flux)) for c in lecteurs]
            await asyncio.sleep(2)
            reconnectes = await flux_equipes(prof)
            arret_flux.set()
            for t in ouverts:
                t.cancel()
            await asyncio.gather(*ouverts, return_exceptions=True)
            for c in lecteurs:
                await c.aclose()
            resultats["coupure"] = {"flux_avant": avant, "flux_apres_coupure": apres_coupure,
                                    "liberation_s": round(time.monotonic() - delai, 1), "flux_reconnectes": reconnectes}

            # 4. Arrêt brutal pendant le calcul de la période 2, redémarrage, reprise
            for i, f in enumerate(equipes):  # une saisie par équipe, pour que la période 2 dépende des brouillons
                c = httpx.AsyncClient(base_url=serveur.url, headers=H)
                await c.post("/api/v1/equipe/connexion", json={"code": codes[f]})
                form = (await c.get("/api/v1/equipe/formulaire")).json()
                marque = min(form["decisions"]["mix"])
                form["decisions"]["mix"][marque]["prix"] = round(form["aide"]["marques"][0]["prix_precedent"] * (0.95 + 0.02 * i))
                (await c.put("/api/v1/equipe/formulaire", json={"version": form["version"], "decisions": form["decisions"]})).raise_for_status()
                await c.aclose()
            brouillons = {}
            for f in equipes:
                c = httpx.AsyncClient(base_url=serveur.url, headers=H)
                await c.post("/api/v1/equipe/connexion", json={"code": codes[f]})
                form = (await c.get("/api/v1/equipe/formulaire")).json()
                brouillons[f] = (form["version"], form["decisions"])
                await c.aclose()
            cloture = asyncio.create_task(prof.post("/api/v1/console/periode/cloturer", timeout=300))
            await asyncio.sleep(0.5)  # le calcul est en cours
            statut_avant = (await prof.get("/api/v1/console/etat")).json()["session"]["statut"]
            serveur.tuer()
            await asyncio.gather(cloture, return_exceptions=True)
            await prof.aclose()
            resultats["redemarrage_s"] = serveur.demarrer()
            prof = await console(serveur.url)
            etat = (await prof.get("/api/v1/console/etat")).json()
            intacts = True
            for f in equipes:
                c = httpx.AsyncClient(base_url=serveur.url, headers=H)
                ok = (await c.post("/api/v1/equipe/connexion", json={"code": codes[f]})).status_code == 200
                form = (await c.get("/api/v1/equipe/formulaire")).json() if ok else {}
                intacts &= ok and (form.get("version"), form.get("decisions")) == brouillons[f]
                await c.aclose()
            (await prof.post("/api/v1/console/periode/cloturer", timeout=300)).raise_for_status()
            apres = await empreinte(prof, 2)
            resultats["arret_brutal"] = {"statut_au_moment_de_l_arret": statut_avant, "statut_apres_redemarrage": etat["session"]["statut"],
                                         "periode": etat["session"]["periode"], "brouillons_intacts": intacts, "empreinte_2": apres}
            manifeste = (await prof.get("/api/v1/console/export/manifeste.json")).json()
            await prof.aclose()
        finally:
            serveur.arreter()

        # Partie témoin : mêmes décisions rejouées sans incident par `acastrat rejouer`
        chemin = Path(tmp) / "manifeste.json"
        chemin.write_text(json.dumps(manifeste), encoding="utf-8")
        commande = [sys.executable, "-m", "acastrat.outils.cli", "rejouer", "--manifeste", str(chemin)]
        r = await asyncio.to_thread(subprocess.run, commande, capture_output=True, text=True, cwd=RACINE, check=False)
        resultats["arret_brutal"]["rejeu_temoin"] = {"code": r.returncode, "sortie": (r.stdout + r.stderr).strip().splitlines()[-3:]}
        resultats["latences"] = mesures.tableau()
        resultats["erreurs"] = dict(mesures.erreurs)
    return resultats


def rapport(r: dict[str, Any]) -> str:
    lat = {x["requete"]: x for x in r["latences"]}
    p95_saisie = max(lat[k]["p95"] for k in ("formulaire", "enregistrer") if k in lat)
    ab = r["arret_brutal"]
    co = r["coupure"]
    criteres = [
        ("Démarrage jusqu'au serveur prêt < 15 s", f"{r['demarrage_s']:.1f} s", r["demarrage_s"] < 15),
        (f"{r['clients']} clients simultanés, flux temps réel ouverts", f"{r['flux_ouverts_mi_parcours']} flux à mi-parcours",
         r["flux_ouverts_mi_parcours"] >= r["clients"]),
        ("API pendant la saisie < 300 ms au 95e centile (formulaire, enregistrement)", f"{p95_saisie:.0f} ms", p95_saisie < 300),
        ("Simulation d'une période sous charge < 10 s", f"{r['cloture_s']:.1f} s", r["cloture_ok"] and r["cloture_s"] < 10),
        ("Mémoire du serveur < 2 Go", f"{max(r['memoire_max_mo'] or 0, r['memoire_apres_calcul_mo']):.0f} Mo",
         max(r["memoire_max_mo"] or 0, r["memoire_apres_calcul_mo"]) < 2048),
        ("Coupure du Wi-Fi : flux libérés puis rouverts", f"{co['flux_avant']} → {co['flux_apres_coupure']} → {co['flux_reconnectes']}",
         co["flux_apres_coupure"] == 0 and co["flux_reconnectes"] == co["flux_avant"]),
        ("Arrêt brutal pendant le calcul : période rouverte, brouillons intacts",
         f"{ab['statut_au_moment_de_l_arret']} → {ab['statut_apres_redemarrage']}, brouillons {'intacts' if ab['brouillons_intacts'] else 'ALTÉRÉS'}",
         ab["statut_apres_redemarrage"] == "ouverte" and ab["brouillons_intacts"]),
        ("Après l'arrêt brutal, le calcul repris est identique au rejeu témoin", f"rejeu : code {ab['rejeu_temoin']['code']}",
         ab["rejeu_temoin"]["code"] == 0),
        ("Aucune erreur serveur", ", ".join(f"{k} ×{v}" for k, v in r["erreurs"].items()) or "aucune", not r["erreurs"]),
    ]
    lignes = [
        "# Jalon PP2 : partie à blanc scriptée",
        "",
        (f"Produit par `tools/pp2/charge.py` ({r['clients']} clients, {r['duree']} s de saisie, scénario `{SCENARIO}`, "
         "serveur réel avec son processus de calcul, sur le poste de développement). Les cibles viennent de `09-architecture.md` §1."),
        "",
        "| Critère | Mesure | Résultat |",
        "|---|---|---|",
        *[f"| {c} | {m} | {'atteint' if ok else 'NON ATTEINT'} |" for c, m, ok in criteres],
        "",
        "## Latences (ms)",
        "",
        "| Requête | Nombre | Médiane | 95e centile | Maximum |",
        "|---|---:|---:|---:|---:|",
        *[f"| {x['requete']} | {x['n']} | {x['p50']:.0f} | {x['p95']:.0f} | {x['max']:.0f} |" for x in r["latences"]],
        "",
        (f"Saisie : {r['bilans']['enregistrements']} enregistrements, {r['bilans']['conflits']} conflits entre coéquipiers "
         f"(refusés puis relus, comportement attendu), {r['bilans']['notifications']} notifications reçues par les flux. "
         f"Lecture des rapports par tous les clients juste après la publication : {r['lecture_rapports_s']:.1f} s. "
         f"Redémarrage après l'arrêt brutal : {r['redemarrage_s']:.1f} s ; libération des flux coupés : {co['liberation_s']} s."),
        "",
        ("Le « contrôle » des décisions passe par l'unique processus de calcul : sous forte saisie simultanée, il attend son tour. "
         "Il ne bloque pas la saisie (l'enregistrement est immédiat) ; son délai est mesuré à part."),
        "",
    ]
    return "\n".join(lignes)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--clients", type=int, default=30)
    p.add_argument("--duree", type=float, default=90, help="durée de la saisie simulée (s)")
    p.add_argument("--rythme", type=float, default=8, help="intervalle moyen entre deux saisies d'un même client (s)")
    p.add_argument("--port", type=int, default=8899)
    p.add_argument("--graine", type=int, default=7)
    p.add_argument("--rapport", type=Path)
    p.add_argument("--json", type=Path)
    args = p.parse_args()
    r = asyncio.run(repetition(args))
    texte = rapport(r)
    print(texte)
    if args.rapport:
        args.rapport.parent.mkdir(parents=True, exist_ok=True)
        args.rapport.write_text(texte, encoding="utf-8")
    if args.json:
        args.json.write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if "NON ATTEINT" not in texte else 1


if __name__ == "__main__":
    sys.exit(main())
