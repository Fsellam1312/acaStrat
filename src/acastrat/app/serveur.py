"""Serveur HTTP : API REST des équipes et de la console, interface statique, sur un seul port (ADR-002, ADR-006).

- Équipes : `/api/v1/equipe/...`. L'entreprise est déduite du jeton signé (cookie `HttpOnly`), jamais d'un paramètre.
  Les rapports servis sont les sorties d'équipe calculées à partir de la seule vue 𝓘_{F,t}.
- Console : `/api/v1/console/...`, accessible depuis le poste de l'enseignant seulement (adresses de `hotes_console`),
  avec mot de passe (défini à la première connexion).
- Toute écriture exige l'en-tête `X-Acastrat: 1` (protection contre les requêtes intersites).
- `/api/v1/flux` : flux d'événements serveur (SSE) qui signale les changements ; les clients relisent alors l'API.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import json
from collections.abc import AsyncIterator
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ..engine.registre import chemin_registre_par_defaut
from . import salle
from .base import Base
from .salle import adresses_locales
from .securite import (
    LimiteTentatives,
    empreinte_code,
    hacher_mot_de_passe,
    normaliser_code,
    nouveau_secret,
    signer,
    verifier,
    verifier_mot_de_passe,
)
from .service import ErreurService, Service

COOKIE_EQUIPE, COOKIE_CONSOLE = "acastrat_equipe", "acastrat_console"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PING_FLUX = 15.0  # secondes entre deux commentaires de maintien du flux
ENTETE_ECRITURE = "x-acastrat"
STATIQUE = Path(__file__).parent / "static"
PAGE_TEST = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>acaStrat : test du réseau</title></head>
<body style="font-family:system-ui,sans-serif;margin:0;display:grid;place-items:center;min-height:100vh;background:#f0fdf4;color:#14532d">
<main style="text-align:center;padding:2rem"><div style="font-size:4rem">✓</div>
<h1 style="font-size:1.5rem">Cet appareil atteint le serveur acaStrat.</h1>
<p>Le réseau laisse passer les équipes ({ip}). L'enseignant le voit sur sa console.</p>
<p><a href="/" style="color:#166534">Ouvrir acaStrat</a></p></main></body></html>"""


@dataclasses.dataclass
class Config:
    base: Path | str = "donnees/acastrat.sqlite"
    scenarios: Path = Path("scenarios")
    registre: Path | None = None
    hotes_console: frozenset[str] = frozenset({"127.0.0.1", "::1", "localhost"})
    processus: bool = True  # calculs dans un processus séparé (False : fil d'exécution, pour les tests)


# -- corps des requêtes ------------------------------------------------------------------------
class Connexion(BaseModel):
    code: str = Field(min_length=4, max_length=32)
    pseudo: str = Field(default="", max_length=40)


class Brouillon(BaseModel):
    version: int
    decisions: dict[str, Any]
    journal: dict[str, Any] | None = None


class Decisions(BaseModel):
    decisions: dict[str, Any]


class Version(BaseModel):
    version: int


class MotDePasse(BaseModel):
    mot_de_passe: str = Field(min_length=6, max_length=200)


class NouvelleSession(BaseModel):
    nom: str = Field(min_length=1, max_length=80)
    scenario: str
    periodes: int = Field(ge=1, le=20)
    graine: int | None = None
    places: dict[str, str]  # entreprise -> "humain" | "volume:normal" | "reconduction" …
    entrainement: bool = False  # la période 1 sert d'entraînement ; la partie recommence ensuite avec les mêmes codes


class Action(BaseModel):
    action: dict[str, Any]


def telechargement(contenu: bytes, nom: str, type_: str) -> Response:
    return Response(contenu, media_type=type_, headers={"Content-Disposition": f'attachment; filename="{nom}"', "Cache-Control": "no-store"})


def creer_app(config: Config | None = None, executeur: Executor | None = None) -> FastAPI:
    config = config or Config()
    registre_texte = Path(config.registre or chemin_registre_par_defaut()).read_text(encoding="utf-8")

    @contextlib.asynccontextmanager
    async def cycle(app: FastAPI) -> AsyncIterator[None]:
        base = Base(config.base)
        if base.parametre("secret") is None:
            base.definir_parametre("secret", nouveau_secret())
        ex = executeur
        propre = ex is None
        if ex is None:
            if config.processus:
                import multiprocessing

                ex = ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn"))
            else:
                ex = ThreadPoolExecutor(max_workers=1)
        app.state.service = Service(base, ex, Path(config.scenarios), registre_texte)
        app.state.service.reprise()
        app.state.secret = base.parametre("secret")
        app.state.limite = LimiteTentatives()
        app.state.presence = salle.Presence()
        try:
            yield
        finally:
            if propre:
                ex.shutdown(wait=False, cancel_futures=True)
            base.fermer()

    app = FastAPI(title="acaStrat", version="1", lifespan=cycle, docs_url=None, redoc_url=None)

    @app.exception_handler(ErreurService)
    async def _erreur(_: Request, exc: ErreurService) -> JSONResponse:
        return JSONResponse({"detail": exc.message, "erreur": exc.details}, status_code=exc.statut)

    def service(request: Request) -> Service:
        return request.app.state.service

    def ecriture(request: Request) -> None:
        if request.headers.get(ENTETE_ECRITURE) != "1":
            raise HTTPException(403, "en-tête X-Acastrat manquant")

    def cookie(reponse: Response, nom: str, valeur: str) -> None:
        reponse.set_cookie(nom, valeur, httponly=True, samesite="strict", max_age=60 * 60 * 24 * 30)

    def client(request: Request) -> str:
        return request.client.host if request.client else "?"

    # -- équipe ---------------------------------------------------------------------------------
    def equipe(request: Request) -> tuple[Any, str, str]:
        charge = verifier(request.app.state.secret, request.cookies.get(COOKIE_EQUIPE))
        if charge is None:
            raise HTTPException(401, "connectez-vous avec le code de votre équipe")
        svc = service(request)
        s = svc.base.session(charge["s"])
        e = svc.base.equipe(charge["s"], charge["f"]) if s is not None else None
        if s is None or not s["active"] or e is None or empreinte_code(e["code"]) != charge["c"]:
            raise HTTPException(401, "session terminée ou code renouvelé : reconnectez-vous")
        request.app.state.presence.vu(client(request), charge["f"])
        return s, charge["f"], charge.get("p") or ""

    @app.post("/api/v1/equipe/connexion", dependencies=[Depends(ecriture)])
    async def connexion_equipe(corps: Connexion, request: Request, reponse: Response) -> dict[str, Any]:
        client = request.client.host if request.client else "?"
        limite: LimiteTentatives = request.app.state.limite
        if limite.bloque(client):
            raise HTTPException(429, "trop de tentatives : patientez une minute")
        e = service(request).base.equipe_par_code(normaliser_code(corps.code))
        if e is None:
            limite.echec(client)
            raise HTTPException(401, "code d'équipe inconnu")
        pseudo = corps.pseudo.strip()[:40]
        cookie(reponse, COOKIE_EQUIPE, signer(request.app.state.secret,
                                              {"s": e["session_id"], "f": e["entreprise"], "c": empreinte_code(e["code"]), "p": pseudo}))
        return {"entreprise": e["entreprise"], "nom": e["nom"]}

    @app.post("/api/v1/equipe/deconnexion", dependencies=[Depends(ecriture)])
    async def deconnexion_equipe(reponse: Response) -> dict[str, bool]:
        reponse.delete_cookie(COOKIE_EQUIPE)
        return {"ok": True}

    @app.get("/api/v1/equipe/etat")
    async def etat_equipe(request: Request) -> dict[str, Any]:
        s, f, pseudo = equipe(request)
        return {**service(request).etat_equipe(s, f), "pseudo": pseudo}

    @app.get("/api/v1/equipe/formulaire")
    async def formulaire(request: Request) -> dict[str, Any]:
        s, f, _ = equipe(request)
        return service(request).formulaire(s, f)

    @app.put("/api/v1/equipe/formulaire", dependencies=[Depends(ecriture)])
    async def enregistrer(corps: Brouillon, request: Request) -> dict[str, Any]:
        s, f, pseudo = equipe(request)
        return service(request).enregistrer(s, f, corps.version, corps.decisions, corps.journal, pseudo or None)

    @app.post("/api/v1/equipe/verifier", dependencies=[Depends(ecriture)])
    async def verifier_decisions(corps: Decisions, request: Request) -> dict[str, Any]:
        s, f, _ = equipe(request)
        return await service(request).verifier(s, f, corps.decisions)

    @app.post("/api/v1/equipe/soumettre", dependencies=[Depends(ecriture)])
    async def soumettre(corps: Version, request: Request) -> dict[str, Any]:
        s, f, pseudo = equipe(request)
        return await service(request).soumettre(s, f, corps.version, pseudo or None)

    @app.get("/api/v1/equipe/rapports")
    async def rapports(request: Request) -> dict[str, Any]:
        s, f, _ = equipe(request)
        return {"periodes": service(request).rapports(s, f)}

    @app.get("/api/v1/equipe/regles")
    async def regles(request: Request) -> dict[str, Any]:
        s, f, _ = equipe(request)
        return service(request).regles(s, f)

    @app.get("/api/v1/equipe/rapports/{t}")
    async def rapport(t: int, request: Request) -> Any:
        s, f, _ = equipe(request)
        return service(request).rapport(s, f, t)

    @app.get("/api/v1/equipe/export.xlsx")
    async def export_equipe(request: Request) -> Response:
        s, f, _ = equipe(request)
        contenu = service(request).classeur_equipe(s, f, s["publiee"])
        return telechargement(contenu, f"acastrat-{f}-periode-{s['publiee']:02d}.xlsx", XLSX)

    # -- console ---------------------------------------------------------------------------------
    def poste_local(request: Request) -> None:
        if (request.client.host if request.client else None) not in config.hotes_console:
            raise HTTPException(403, "la console n'est accessible que depuis le poste de l'enseignant")

    def enseignant(request: Request) -> None:
        poste_local(request)
        charge = verifier(request.app.state.secret, request.cookies.get(COOKIE_CONSOLE))
        stocke = service(request).base.parametre("mot_de_passe")
        if charge is None or stocke is None or charge.get("role") != "console" or charge.get("m") != stocke[-12:]:
            raise HTTPException(401, "connexion de l'enseignant requise")

    @app.get("/api/v1/console/acces", dependencies=[Depends(poste_local)])
    async def acces(request: Request) -> dict[str, bool]:
        stocke = service(request).base.parametre("mot_de_passe")
        try:
            enseignant(request)
            connecte = True
        except HTTPException:
            connecte = False
        return {"mot_de_passe_defini": stocke is not None, "connecte": connecte}

    @app.post("/api/v1/console/mot-de-passe", dependencies=[Depends(poste_local), Depends(ecriture)])
    async def definir_mot_de_passe(corps: MotDePasse, request: Request, reponse: Response) -> dict[str, bool]:
        base = service(request).base
        if base.parametre("mot_de_passe") is not None:
            raise HTTPException(409, "mot de passe déjà défini")
        base.definir_parametre("mot_de_passe", hacher_mot_de_passe(corps.mot_de_passe))
        cookie(reponse, COOKIE_CONSOLE, signer(request.app.state.secret, {"role": "console", "m": base.parametre("mot_de_passe")[-12:]}))
        return {"ok": True}

    @app.post("/api/v1/console/connexion", dependencies=[Depends(poste_local), Depends(ecriture)])
    async def connexion_console(corps: MotDePasse, request: Request, reponse: Response) -> dict[str, bool]:
        base = service(request).base
        stocke = base.parametre("mot_de_passe")
        if not verifier_mot_de_passe(corps.mot_de_passe, stocke):
            raise HTTPException(401, "mot de passe incorrect")
        cookie(reponse, COOKIE_CONSOLE, signer(request.app.state.secret, {"role": "console", "m": stocke[-12:]}))
        return {"ok": True}

    console = [Depends(enseignant)]
    console_ecriture = [Depends(enseignant), Depends(ecriture)]

    @app.get("/api/v1/console/etat", dependencies=console)
    async def etat_console(request: Request) -> dict[str, Any]:
        etat = service(request).etat_console()
        port = request.url.port or 80
        etat["adresses"] = [f"http://{a}:{port}/" for a in adresses_locales()]
        return etat

    def salle_console(request: Request) -> dict[str, Any]:
        port = request.url.port or 80
        svc = service(request)
        adresses = [{"url": f"http://{a}:{port}/", "ip": a, "nature": salle.nature_adresse(a), "qr": salle.qr_svg(f"http://{a}:{port}/")}
                    for a in adresses_locales()]
        flux_equipes = sum(1 for abonne in svc.abonnes.values() if abonne is not None)
        return {"port": port, "adresses": adresses, "test": [f"http://{a['ip']}:{port}/test" for a in adresses],
                "presence": request.app.state.presence.resume(flux_equipes), "pare_feu": request.app.state.pare_feu(port)}

    app.state.pare_feu = salle.etat_pare_feu
    app.state.creer_regle = salle.creer_regle

    @app.get("/api/v1/console/salle", dependencies=console)
    async def salle_etat(request: Request) -> dict[str, Any]:
        return await asyncio.to_thread(salle_console, request)

    @app.post("/api/v1/console/salle/pare-feu", dependencies=console_ecriture)
    async def salle_pare_feu(request: Request) -> dict[str, Any]:
        etat = await asyncio.to_thread(request.app.state.creer_regle, request.url.port or 80)
        return {**(await asyncio.to_thread(salle_console, request)), "pare_feu": etat}

    @app.get("/api/v1/console/scenarios/{nom}", dependencies=console)
    async def scenario(nom: str, request: Request) -> dict[str, Any]:
        return service(request).scenario(nom)

    @app.post("/api/v1/console/sessions", dependencies=console_ecriture)
    async def creer_session(corps: NouvelleSession, request: Request) -> dict[str, Any]:
        return await service(request).creer_session(corps.nom, corps.scenario, corps.periodes, corps.places, corps.graine, corps.entrainement)

    @app.post("/api/v1/console/recommencer", dependencies=console_ecriture)
    async def recommencer(request: Request) -> dict[str, Any]:
        return await service(request).recommencer()

    @app.get("/api/v1/console/classement", dependencies=console)
    async def classement(request: Request) -> dict[str, Any]:
        return service(request).classement()

    @app.post("/api/v1/console/periode/cloturer", dependencies=console_ecriture)
    async def cloturer(request: Request) -> dict[str, Any]:
        return await service(request).cloturer()

    @app.post("/api/v1/console/periode/rouvrir", dependencies=console_ecriture)
    async def rouvrir(request: Request) -> dict[str, Any]:
        return service(request).rouvrir()

    @app.post("/api/v1/console/periode/publier", dependencies=console_ecriture)
    async def publier(request: Request) -> dict[str, Any]:
        return service(request).publier()

    @app.get("/api/v1/console/catalogue", dependencies=console)
    async def catalogue(request: Request) -> Any:
        return await service(request).catalogue()

    @app.get("/api/v1/console/actions", dependencies=console)
    async def actions(request: Request) -> Any:
        return await service(request).actions()

    @app.post("/api/v1/console/actions", dependencies=console_ecriture)
    async def ajouter_action(corps: Action, request: Request) -> Any:
        return await service(request).ajouter_action(corps.action)

    @app.delete("/api/v1/console/actions/{rang}", dependencies=console_ecriture)
    async def retirer_action(rang: int, request: Request) -> Any:
        return await service(request).retirer_action(rang)

    @app.get("/api/v1/console/interne/{t}", dependencies=console)
    async def interne(t: int, request: Request) -> Any:
        return await service(request).interne(t)

    @app.get("/api/v1/console/export/partie.xlsx", dependencies=console)
    async def export_partie(request: Request) -> Response:
        svc = service(request)
        s = svc.session()
        return telechargement(await svc.classeur_partie(), f"acastrat-session-{s['id']}.xlsx", XLSX)

    @app.get("/api/v1/console/export/equipes/{entreprise}.xlsx", dependencies=console)
    async def export_equipe_console(entreprise: str, request: Request) -> Response:
        svc = service(request)
        return telechargement(svc.classeur_equipe_console(entreprise), f"acastrat-{entreprise}.xlsx", XLSX)

    @app.get("/api/v1/console/export/manifeste.json", dependencies=console)
    async def export_manifeste(request: Request) -> Response:
        svc = service(request)
        m = svc.manifeste()
        contenu = json.dumps(m, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
        return telechargement(contenu, f"acastrat-manifeste-p{m['periodes']:02d}.json", "application/json")

    @app.get("/api/v1/console/sauvegarde", dependencies=console)
    async def sauvegarde(request: Request) -> Response:
        return telechargement(service(request).sauvegarde(), "acastrat-sauvegarde.sqlite", "application/octet-stream")

    @app.get("/api/v1/console/sauvegardes", dependencies=console)
    async def sauvegardes(request: Request) -> Any:
        return {"sauvegardes": service(request).sauvegardes()}

    @app.get("/api/v1/console/sauvegardes/{nom}", dependencies=console)
    async def sauvegarde_enregistree(nom: str, request: Request) -> Response:
        return telechargement(service(request).sauvegarde_enregistree(nom), nom, "application/octet-stream")

    @app.post("/api/v1/console/restaurer", dependencies=console_ecriture)
    async def restaurer(request: Request) -> Any:
        return await service(request).restaurer(await request.body())

    @app.post("/api/v1/console/equipes/{entreprise}/code", dependencies=console_ecriture)
    async def renouveler_code(entreprise: str, request: Request) -> dict[str, Any]:
        return service(request).renouveler_code(entreprise)

    @app.get("/api/v1/console/rapports/{t}/{entreprise}", dependencies=console)
    async def rapport_console(t: int, entreprise: str, request: Request) -> Any:
        return service(request).rapport_console(t, entreprise)

    @app.get("/api/v1/console/manifeste", dependencies=console)
    async def manifeste(request: Request) -> Any:
        return service(request).manifeste()

    # -- flux d'événements serveur ------------------------------------------------------------------
    @app.get("/api/v1/flux")
    async def flux(request: Request, limite: int | None = None) -> StreamingResponse:
        """Équipe : changements de session et de son brouillon ; console : tous les changements.
        `limite` arrête le flux après ce nombre de messages (tests)."""
        try:
            enseignant(request)
            abonne: str | None = None
        except HTTPException:
            _, abonne, _ = equipe(request)
        svc = service(request)
        file = svc.abonner(abonne)

        async def evenements() -> AsyncIterator[str]:
            envoyes = 0
            try:
                yield "retry: 3000\n\n"
                while limite is None or envoyes < limite:
                    try:
                        message = await asyncio.wait_for(file.get(), PING_FLUX)
                    except TimeoutError:
                        if await request.is_disconnected():
                            break
                        yield ": ping\n\n"
                        continue
                    envoyes += 1
                    yield f"data: {json.dumps(message, ensure_ascii=False)}\n\n"
            finally:
                svc.desabonner(file)

        return StreamingResponse(evenements(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    # -- interface ---------------------------------------------------------------------------------
    @app.get("/ping")
    async def ping(request: Request) -> dict[str, str]:
        request.app.state.presence.vu(client(request))
        return {"acastrat": "ok"}

    @app.get("/test", include_in_schema=False)
    async def test_reseau(request: Request) -> HTMLResponse:
        """Page à ouvrir depuis un téléphone : si elle s'affiche, le réseau laisse passer les équipes."""
        ip = client(request)
        if request.app.state.presence.ping(ip, request.headers.get("user-agent", "")):
            service(request).notifier("salle")
        return HTMLResponse(PAGE_TEST.replace("{ip}", ip), headers={"Cache-Control": "no-store"})

    if (STATIQUE / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=STATIQUE / "assets"), name="assets")

    @app.get("/{chemin:path}", include_in_schema=False)
    async def interface(chemin: str, request: Request) -> Any:
        if chemin.startswith("api/"):
            raise HTTPException(404, "route inconnue")
        request.app.state.presence.vu(client(request))
        index = STATIQUE / "index.html"
        if not index.is_file():
            return JSONResponse({"detail": "interface non compilée (web/ : npm run build)"}, status_code=503)
        return FileResponse(index, headers={"Cache-Control": "no-store"})

    return app
