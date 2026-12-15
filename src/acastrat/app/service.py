"""Logique de session : création, formulaires, vérification, soumission, clôture, publication (`09` §5.2).

Statuts de la période en cours (colonne `sessions.statut`) :
- `ouverte` : les équipes saisissent ; brouillons enregistrés avec numéro de version ;
- `calcul` : clôture en cours (saisie refusée) ; un arrêt brutal laisse la période dans cet état, la clôture se relance ;
- `simulee` : résultats calculés et enregistrés, invisibles des équipes ; l'enseignant publie ou rouvre ;
- `terminee` : dernière période publiée.

À la clôture, chaque équipe humaine est jouée avec son dernier brouillon enregistré s'il passe le contrôle de
l'étape 0, sinon avec le jeu par défaut du moteur (reconduction) ; le statut « soumis » signale seulement que
l'équipe a terminé (journal D30).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import math
import secrets
import tempfile
import time
from collections.abc import Callable, Mapping
from concurrent.futures import Executor
from pathlib import Path
from typing import Any

import yaml

from .. import __version__
from ..engine.erreurs import ErreurMoteur
from ..outils.rapport_excel import ecrire_rapport_equipe
from ..outils.tournoi import lire_place
from . import moteur
from .base import Base
from .securite import nouveau_code

OUVERTE, CALCUL, SIMULEE, TERMINEE = "ouverte", "calcul", "simulee", "terminee"
FORMAT_MANIFESTE = 1
SAUVEGARDES_GARDEES = 30
TAILLE_MAX_SAUVEGARDE = 512 * 1024 * 1024


MAX_PREVISIONS = 40
INDICATEURS_JOURNAL = ("ventes", "part_valeur", "part_volume", "contribution_nette")


def nettoyer_journal(journal: Any, marques: set[str]) -> dict[str, Any] | None:
    """Journal de prévisions d'un brouillon : seules les lignes complètes et cohérentes sont gardées.
    Le journal n'est jamais bloquant (il est facultatif) mais ne doit pas pouvoir faire échouer la clôture."""
    if not isinstance(journal, dict) or not isinstance(journal.get("previsions"), list):
        return None

    def nombre(x: Any) -> bool:
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

    previsions = []
    for p in journal["previsions"][:MAX_PREVISIONS]:
        if not isinstance(p, dict) or p.get("indicateur") not in INDICATEURS_JOURNAL or not nombre(p.get("valeur")):
            continue
        ligne: dict[str, Any] = {"indicateur": p["indicateur"], "valeur": float(p["valeur"])}
        if p["indicateur"] != "contribution_nette":
            if p.get("marque") not in marques:
                continue
            ligne["marque"] = p["marque"]
        i = p.get("intervalle")
        if isinstance(i, (list, tuple)) and len(i) == 2 and all(nombre(x) for x in i) and i[0] <= i[1]:
            ligne["intervalle"] = [float(i[0]), float(i[1])]
        previsions.append(ligne)
    return {"previsions": previsions} if previsions else None


class ErreurService(Exception):
    def __init__(self, statut: int, message: str, details: Any = None):
        super().__init__(message)
        self.statut, self.message, self.details = statut, message, details


class Service:
    def __init__(self, base: Base, executeur: Executor, dossier_scenarios: Path, registre_texte: str):
        self.base = base
        self.executeur = executeur
        self.dossier_scenarios = dossier_scenarios
        self.registre_texte = registre_texte
        self.verrou_calcul = asyncio.Lock()
        self.abonnes: dict[asyncio.Queue[dict[str, Any]], str | None] = {}  # file -> entreprise (None : console)
        self.dossier_sauvegardes = None if base.chemin == ":memory:" else Path(base.chemin).parent / "sauvegardes"

    # -- notifications (flux d'événements serveur) ------------------------------------------------
    def abonner(self, entreprise: str | None) -> asyncio.Queue[dict[str, Any]]:
        file: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self.abonnes[file] = entreprise
        return file

    def desabonner(self, file: asyncio.Queue[dict[str, Any]]) -> None:
        self.abonnes.pop(file, None)

    def notifier(self, type_: str, entreprise: str | None = None, **contenu: Any) -> None:
        """Signale un changement. `entreprise` : seule cette équipe (et la console) est prévenue ; None : tout le monde.
        Le message ne porte aucune donnée de jeu : les clients relisent ce qui les concerne par l'API."""
        message = {"type": type_, **({"entreprise": entreprise} if entreprise else {}), **contenu}
        for file, abonne in list(self.abonnes.items()):
            if abonne is None or entreprise is None or abonne == entreprise:
                with contextlib.suppress(asyncio.QueueFull):
                    file.put_nowait(message)

    async def _calculer(self, fonction: Callable[..., Any], *args: Any) -> Any:
        boucle = asyncio.get_running_loop()
        return await boucle.run_in_executor(self.executeur, fonction, *args)

    # -- lecture -------------------------------------------------------------------------------
    def session(self) -> Any:
        s = self.base.session_active()
        if s is None:
            raise ErreurService(404, "aucune session en cours")
        return s

    def _cfg(self, s: Any) -> dict[str, Any]:
        return moteur.config_session(s)

    def scenarios(self) -> list[str]:
        return sorted(p.name for p in self.dossier_scenarios.glob("*.yaml"))

    def scenario(self, nom: str) -> dict[str, Any]:
        if nom not in self.scenarios():
            raise ErreurService(404, f"scénario inconnu : {nom}")
        texte = (self.dossier_scenarios / nom).read_text(encoding="utf-8")
        try:
            sc, _ = moteur.charger(self.registre_texte, texte)
        except ErreurMoteur as exc:
            raise ErreurService(400, str(exc)) from exc
        return {"nom": nom, "identifiant": sc.identifiant, "description": getattr(sc, "description", ""),
                "entreprises": [{"id": e.id, "nom": getattr(e, "nom", e.id)} for e in sc.entreprises]}

    # -- création ---------------------------------------------------------------------------------
    async def creer_session(self, nom: str, scenario: str, nb_periodes: int, places: Mapping[str, str], graine: int | None,
                            entrainement: bool = False) -> dict[str, Any]:
        chemin = self.dossier_scenarios / scenario
        if scenario not in self.scenarios():
            raise ErreurService(400, f"scénario inconnu : {scenario}")
        if not 1 <= nb_periodes <= 20:
            raise ErreurService(400, "nombre de périodes entre 1 et 20")
        for f, v in places.items():
            try:
                lire_place(v)
            except (ValueError, ErreurMoteur) as exc:
                raise ErreurService(400, f"{f} : {exc}") from exc
        graine = int(graine) if graine is not None else secrets.randbelow(10**6)
        cfg = {"scenario": chemin.read_text(encoding="utf-8"), "registre": self.registre_texte, "graine": graine, "nb_periodes": nb_periodes,
               "places": {f: v for f, v in places.items() if v != "humain"}}
        async with self.verrou_calcul:
            cur = self.base.cx.execute(
                "INSERT INTO sessions(nom, scenario, registre, graine, nb_periodes, places, periode, publiee, statut, active) "
                "VALUES(?,?,?,?,?,?,1,0,?,0)", (nom, cfg["scenario"], cfg["registre"], graine, nb_periodes, json.dumps(places), CALCUL))
            sid = cur.lastrowid
            try:
                r = await self._calculer(moteur.w_initialiser, sid, cfg)
                if not r["humains"]:
                    raise ErreurService(400, "aucune équipe humaine : toutes les entreprises sont des bots")
            except (ErreurMoteur, ErreurService, ValueError) as exc:  # ValueError : bot incompatible avec le scénario ou le niveau
                self.base.cx.execute("DELETE FROM sessions WHERE id=?", (sid,))
                if isinstance(exc, ErreurService):
                    raise
                raise ErreurService(400, str(exc)) from exc
            with self.base.transaction() as cx:
                for f in sorted(r["noms"]):
                    if f in r["humains"]:
                        cx.execute("INSERT INTO equipes(session_id, entreprise, nom, code) VALUES(?,?,?,?)", (sid, f, r["noms"][f], nouveau_code()))
                self.base.ecrire_resultats(cx, sid, 0, r)
                self._ouvrir(cx, sid, 1, r["formulaires"])
                cx.execute("UPDATE sessions SET active=0")
                cx.execute("UPDATE sessions SET statut=?, active=1 WHERE id=?", (OUVERTE, sid))
                if entrainement:
                    self.base.definir_parametre(f"entrainement:{sid}", "1")
        self.notifier("etat")
        return self.etat_console()

    def reprise(self) -> None:
        """Au démarrage : une clôture interrompue (arrêt brutal) n'a rien écrit ; la période redevient ouverte."""
        with self.base.transaction() as cx:
            cx.execute("DELETE FROM sessions WHERE statut=? AND active=0 AND publiee=0", (CALCUL,))
            cx.execute("UPDATE sessions SET statut=? WHERE statut=?", (OUVERTE, CALCUL))

    def _ouvrir(self, cx: Any, sid: int, periode: int, formulaires: Mapping[str, Any]) -> None:
        for f, form in formulaires.items():
            self.base.ecrire_brouillon(sid, f, periode, form["defaut"], None, 0, False, None)

    # -- période d'entraînement -----------------------------------------------------------------------
    def entrainement(self, sid: int) -> bool:
        """Vrai tant que la session joue sa période d'entraînement (avant « Recommencer la partie »)."""
        return self.base.parametre(f"entrainement:{sid}") == "1"

    def generation(self, sid: int) -> int:
        """Numéro de la manche : augmente à chaque « Recommencer la partie » (les interfaces oublient alors leurs rapports)."""
        return int(self.base.parametre(f"generation:{sid}") or 0)

    async def recommencer(self) -> dict[str, Any]:
        """Remet la partie au début de la période 1, mêmes équipes et mêmes codes : tout ce qui a été joué (décisions,
        actions de console, résultats, brouillons) est effacé, l'état initial (période 0) est gardé. Sert après la période
        d'entraînement. La partie effacée reste dans une sauvegarde automatique."""
        async with self.verrou_calcul:
            s = self.session()
            sid = s["id"]
            if s["periode"] == 1 and s["publiee"] == 0 and s["statut"] == OUVERTE and not self.entrainement(sid):
                raise ErreurService(409, "la partie n'a pas encore commencé : rien à recommencer")
            self.sauvegarde_auto(f"session-{sid}-avant-recommencer")
            with self.base.transaction() as cx:
                for table in ("soumises", "journaux", "console", "empreintes", "sorties", "console_sorties", "brouillons"):
                    cx.execute(f"DELETE FROM {table} WHERE session_id=? AND periode>=1", (sid,))
                cx.execute("DELETE FROM formulaires WHERE session_id=? AND periode>=2", (sid,))
                formulaires = {r["entreprise"]: json.loads(r["contenu"]) for r in cx.execute(
                    "SELECT entreprise, contenu FROM formulaires WHERE session_id=? AND periode=1", (sid,))}
                self._ouvrir(cx, sid, 1, formulaires)
                cx.execute("UPDATE sessions SET periode=1, publiee=0, statut=? WHERE id=?", (OUVERTE, sid))
                self.base.definir_parametre(f"entrainement:{sid}", "0")
                self.base.definir_parametre(f"generation:{sid}", str(self.generation(sid) + 1))
            await self._calculer(moteur.w_oublier, sid)
        self.notifier("etat")
        return self.etat_console()

    def classement(self) -> dict[str, Any]:
        """Classement public de chaque période publiée (pour la projection en classe) : indice, chiffre d'affaires,
        contribution nette et lancements. Ce sont les actualités que reçoivent toutes les équipes."""
        s = self.session()
        sid = s["id"]
        places = json.loads(s["places"])
        humaine = next((e["entreprise"] for e in self.base.equipes(sid)), None)
        noms = {str(e["id"]): str(e.get("nom", e["id"])) for e in yaml.safe_load(s["scenario"]).get("entreprises", [])}
        noms.update({e["entreprise"]: e["nom"] for e in self.base.equipes(sid)})
        periodes = []
        for t in range(s["publiee"] + 1):
            sortie = self.base.sortie(sid, t, humaine) if humaine else None
            if sortie is None:
                continue
            a = sortie["actualites"]
            marques = {b["marque"]: b for m in a.get("marches", {}).values() for b in m.get("marques", [])}
            lancements = [{"entreprise": b["entreprise"], "nom": b["nom"]} for b in marques.values() if b.get("nouvelle")]
            periodes.append({"periode": t, "lancements": lancements, "entreprises": [
                {k: e[k] for k in ("entreprise", "indice", "chiffre_affaires", "contribution_nette")} for e in a["entreprises"]]})
        return {"session": s["nom"], "publiee": s["publiee"], "nb_periodes": s["nb_periodes"], "statut": s["statut"],
                "entrainement": self.entrainement(sid), "noms": noms,
                "humains": sorted(f for f, v in places.items() if v == "humain"), "periodes": periodes}

    # -- équipe ------------------------------------------------------------------------------------
    def etat_equipe(self, s: Any, entreprise: str) -> dict[str, Any]:
        e = self.base.equipe(s["id"], entreprise)
        b = self.base.brouillon(s["id"], entreprise, s["periode"])
        return {"session": s["nom"], "entreprise": entreprise, "nom_entreprise": e["nom"], "periode": s["periode"],
                "statut": s["statut"], "nb_periodes": s["nb_periodes"], "publiee": s["publiee"],
                "soumis": bool(b and b["soumis"]), "entrainement": self.entrainement(s["id"]),
                "generation": self.generation(s["id"])}

    def formulaire(self, s: Any, entreprise: str) -> dict[str, Any]:
        t = s["periode"]
        aide = self.base.formulaire(s["id"], t, entreprise)
        b = self.base.brouillon(s["id"], entreprise, t)
        if aide is None or b is None:
            raise ErreurService(404, "aucun formulaire pour cette période")
        prets = [{"montant": a.get("montant"), "taux": a.get("taux"), "duree": a.get("duree")}
                 for a in self.base.console(s["id"], t) if a.get("type") == "pret" and a.get("entreprise") == entreprise]
        if prets:  # un prêt accordé en cours de période augmente aussitôt le budget affiché
            aide = {**aide, "budget": aide["budget"] + sum(float(p["montant"] or 0) for p in prets)}
        return {"periode": t, "modifiable": s["statut"] == OUVERTE, "aide": aide, "prets": prets, **b}

    def enregistrer(self, s: Any, entreprise: str, version: int, decisions: Any, journal: Any, auteur: str | None) -> dict[str, Any]:
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "la période est clôturée : les décisions ne sont plus modifiables")
        if not isinstance(decisions, dict):
            raise ErreurService(400, "un jeu de décisions (objet JSON) est attendu")
        b = self.base.brouillon(s["id"], entreprise, s["periode"])
        if b["version"] != version:
            raise ErreurService(409, "un coéquipier a enregistré entre-temps : rechargez le formulaire", {"version": b["version"]})
        aide = self.base.formulaire(s["id"], s["periode"], entreprise) or {}
        marques = {m["id"] for m in aide.get("marques", [])} | set(aide.get("prochaines_marques", {}).values())
        journal = nettoyer_journal(journal, marques)
        self.base.ecrire_brouillon(s["id"], entreprise, s["periode"], decisions, journal, version + 1, False, auteur)
        self.notifier("brouillon", entreprise, version=version + 1)
        return {"version": version + 1, "soumis": False}

    async def verifier(self, s: Any, entreprise: str, decisions: Any) -> dict[str, Any]:
        if not isinstance(decisions, dict):
            raise ErreurService(400, "un jeu de décisions (objet JSON) est attendu")
        historique = self.base.historique(s["id"], s["periode"] - 1)
        return await self._calculer(moteur.w_verifier, s["id"], self._cfg(s), historique, entreprise, decisions,
                                    self.base.console(s["id"], s["periode"]))

    async def soumettre(self, s: Any, entreprise: str, version: int, auteur: str | None) -> dict[str, Any]:
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "la période est clôturée")
        b = self.base.brouillon(s["id"], entreprise, s["periode"])
        if b["version"] != version:
            raise ErreurService(409, "un coéquipier a enregistré entre-temps : rechargez le formulaire", {"version": b["version"]})
        r = await self.verifier(s, entreprise, b["decisions"])
        if not r["ok"]:
            raise ErreurService(422, r["erreur"]["message"], r["erreur"])
        s = self.session()  # la période a pu être clôturée pendant la vérification
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "la période est clôturée")
        self.base.ecrire_brouillon(s["id"], entreprise, s["periode"], b["decisions"], b["journal"], version, True, auteur)
        self.notifier("brouillon", entreprise, version=version)
        return {"version": version, "soumis": True, "validation": r["validation"]}

    def regles(self, s: Any, entreprise: str) -> dict[str, Any]:
        """Règles publiées utiles à la lecture des rapports (noms des marchés, segments, attributs, axes, études)."""
        aide = self.base.formulaire(s["id"], 1, entreprise)
        if aide is None:
            raise ErreurService(404, "règles indisponibles")
        entreprises = yaml.safe_load(s["scenario"]).get("entreprises", [])
        return {**aide["regles"], "etudes": {e["type"]: e["nom"] for e in aide["etudes"]},
                "entreprises": {str(e["id"]): str(e.get("nom", e["id"])) for e in entreprises}}

    def rapports(self, s: Any, entreprise: str) -> list[int]:
        return list(range(s["publiee"] + 1))

    def rapport(self, s: Any, entreprise: str, t: int) -> Any:
        if not 0 <= t <= s["publiee"]:
            raise ErreurService(404, "rapport non publié")
        return self.base.sortie(s["id"], t, entreprise)

    # -- console ------------------------------------------------------------------------------------
    def etat_console(self) -> dict[str, Any]:
        s = self.base.session_active()
        if s is None:
            return {"session": None, "scenarios": self.scenarios()}
        t = s["periode"]
        brouillons = self.base.brouillons(s["id"], t)
        equipes = [{"entreprise": e["entreprise"], "nom": e["nom"], "code": e["code"],
                    "soumis": bool(brouillons.get(e["entreprise"], {}).get("soumis")),
                    "version": brouillons.get(e["entreprise"], {}).get("version", 0),
                    "modifie_le": brouillons.get(e["entreprise"], {}).get("modifie_le")} for e in self.base.equipes(s["id"])]
        return {"session": {"id": s["id"], "nom": s["nom"], "graine": s["graine"], "nb_periodes": s["nb_periodes"], "periode": t,
                            "publiee": s["publiee"], "statut": s["statut"], "places": json.loads(s["places"]),
                            "entrainement": self.entrainement(s["id"]), "generation": self.generation(s["id"])},
                "equipes": equipes, "console": self.base.console(s["id"], t), "scenarios": self.scenarios()}

    async def cloturer(self) -> dict[str, Any]:
        async with self.verrou_calcul:
            s = self.session()
            if s["statut"] not in (OUVERTE, CALCUL):
                raise ErreurService(409, f"période {s['periode']} : statut « {s['statut']} », rien à clôturer")
            sid, t = s["id"], s["periode"]
            self.base.cx.execute("UPDATE sessions SET statut=? WHERE id=?", (CALCUL, sid))
            self.notifier("etat")
            historique = self.base.historique(sid, t - 1)
            cfg = self._cfg(s)
            console_t = self.base.console(sid, t)
            humaines, journaux, rejetes = {}, {}, {}
            for f, b in self.base.brouillons(sid, t).items():
                v = await self._calculer(moteur.w_verifier, sid, cfg, historique, f, b["decisions"], console_t)
                if v["ok"]:
                    humaines[f] = b["decisions"]
                else:
                    rejetes[f] = v["erreur"]
                if b["journal"]:
                    journaux[f] = b["journal"]
            try:
                r = await self._calculer(moteur.w_simuler, sid, cfg, historique, humaines, journaux, console_t)
            except ErreurMoteur as exc:
                self.base.cx.execute("UPDATE sessions SET statut=? WHERE id=?", (OUVERTE, sid))
                self.notifier("etat")
                raise ErreurService(409, f"la simulation a échoué : {exc}") from exc
            r["console"]["brouillons_refuses"] = rejetes
            with self.base.transaction() as cx:
                self.base.ecrire_resultats(cx, sid, t, r)
                cx.execute("UPDATE sessions SET statut=? WHERE id=?", (SIMULEE, sid))
        self.notifier("etat")
        return self.etat_console()

    def rouvrir(self) -> dict[str, Any]:
        s = self.session()
        if s["statut"] not in (SIMULEE, CALCUL):
            raise ErreurService(409, "seule une période clôturée et non publiée peut être rouverte")
        with self.base.transaction() as cx:
            self.base.effacer_periode(cx, s["id"], s["periode"])
            cx.execute("UPDATE sessions SET statut=? WHERE id=?", (OUVERTE, s["id"]))
        self.notifier("etat")
        return self.etat_console()

    def publier(self) -> dict[str, Any]:
        s = self.session()
        if s["statut"] != SIMULEE:
            raise ErreurService(409, "clôturez la période avant de la publier")
        sid, t = s["id"], s["periode"]
        with self.base.transaction() as cx:
            if t < s["nb_periodes"]:
                formulaires = {r["entreprise"]: json.loads(r["contenu"]) for r in cx.execute(
                    "SELECT entreprise, contenu FROM formulaires WHERE session_id=? AND periode=?", (sid, t + 1))}
                self._ouvrir(cx, sid, t + 1, formulaires)
                cx.execute("UPDATE sessions SET publiee=?, periode=?, statut=? WHERE id=?", (t, t + 1, OUVERTE, sid))
            else:
                cx.execute("UPDATE sessions SET publiee=?, statut=? WHERE id=?", (t, TERMINEE, sid))
        self.sauvegarde_auto(f"session-{sid}-periode-{t:02d}")
        self.notifier("etat")
        return self.etat_console()

    def _historique_simule(self, s: Any) -> list[dict[str, Any]]:
        """Périodes simulées (la période en cours comprise si elle est simulée mais pas encore publiée)."""
        derniere = s["periode"] if s["statut"] in (SIMULEE, TERMINEE) else s["periode"] - 1
        return self.base.historique(s["id"], derniere)

    async def catalogue(self) -> dict[str, Any]:
        s = self.session()
        return await self._calculer(moteur.w_catalogue, s["id"], self._cfg(s), self.base.historique(s["id"], s["periode"] - 1))

    async def actions(self) -> dict[str, Any]:
        """Actions de la période en cours, contrôlées par le moteur (résultat normalisé ou message d'erreur)."""
        s = self.session()
        actions = self.base.console(s["id"], s["periode"])
        controle = await self._calculer(moteur.w_actions, s["id"], self._cfg(s), self.base.historique(s["id"], s["periode"] - 1), actions)
        return {"periode": s["periode"], "modifiable": s["statut"] == OUVERTE, "actions": controle}

    async def ajouter_action(self, action: Any) -> dict[str, Any]:
        s = self.session()
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "les actions de console se saisissent pendant que la période est ouverte")
        if not isinstance(action, dict) or action.get("type") not in ("pret", "evenement"):
            raise ErreurService(400, "action attendue : objet avec un champ « type » (pret ou evenement)")
        action = {k: v for k, v in action.items() if k not in ("periode", "periode_annonce", "id")}
        existantes = self.base.console(s["id"], s["periode"])
        controle = await self._calculer(moteur.w_actions, s["id"], self._cfg(s), self.base.historique(s["id"], s["periode"] - 1),
                                        [*existantes, action])
        if not controle[-1]["ok"]:
            raise ErreurService(422, controle[-1]["erreur"])
        s = self.session()
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "la période a été clôturée entre-temps")
        self.base.ajouter_action(s["id"], s["periode"], action)
        self.notifier("actions")
        if action["type"] == "pret":
            self.notifier("formulaire", action["entreprise"])
        return await self.actions()

    async def retirer_action(self, rang: int) -> dict[str, Any]:
        s = self.session()
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "les actions de console se modifient pendant que la période est ouverte")
        actions = self.base.console(s["id"], s["periode"])
        if not 0 <= rang < len(actions):
            raise ErreurService(404, "action inconnue")
        with self.base.transaction() as cx:
            cx.execute("DELETE FROM console WHERE session_id=? AND periode=?", (s["id"], s["periode"]))
            for i, a in enumerate(x for k, x in enumerate(actions) if k != rang):
                cx.execute("INSERT INTO console(session_id, periode, rang, action) VALUES(?,?,?,?)",
                           (s["id"], s["periode"], i, json.dumps(a, ensure_ascii=False, sort_keys=True)))
        self.notifier("actions")
        if actions[rang].get("type") == "pret":
            self.notifier("formulaire", actions[rang].get("entreprise"))
        return await self.actions()

    async def interne(self, t: int) -> dict[str, Any]:
        s = self.session()
        historique = self._historique_simule(s)
        if not 0 <= t <= len(historique):
            raise ErreurService(404, "période non simulée")
        return await self._calculer(moteur.w_interne, s["id"], self._cfg(s), historique, t)

    # -- exports et sauvegardes ----------------------------------------------------------------------
    async def classeur_partie(self) -> bytes:
        s = self.session()
        return await self._calculer(moteur.w_classeur, s["id"], self._cfg(s), self._historique_simule(s))

    def classeur_equipe(self, s: Any, entreprise: str, jusqua: int) -> bytes:
        """Rapports d'une équipe (périodes 0 à `jusqua`) au format du classeur papier."""
        equipe = self.base.equipe(s["id"], entreprise)
        periodes = [self.base.sortie(s["id"], t, entreprise) for t in range(jusqua + 1)]
        if any(p is None for p in periodes):
            raise ErreurService(404, "rapports absents")
        noms = {str(e["id"]): str(e.get("nom", e["id"])) for e in yaml.safe_load(s["scenario"]).get("entreprises", [])}
        with tempfile.TemporaryDirectory() as d:
            chemin = Path(d) / "rapport.xlsx"
            ecrire_rapport_equipe(chemin, entreprise, periodes, equipe["nom"] if equipe else noms.get(entreprise))
            return chemin.read_bytes()

    def classeur_equipe_console(self, entreprise: str) -> bytes:
        s = self.session()
        if entreprise not in json.loads(s["places"]):
            raise ErreurService(404, "entreprise inconnue")
        return self.classeur_equipe(s, entreprise, len(self._historique_simule(s)))

    def sauvegarde(self) -> bytes:
        with tempfile.TemporaryDirectory() as d:
            chemin = Path(d) / "acastrat.sqlite"
            self.base.sauvegarder(chemin)
            return chemin.read_bytes()

    def sauvegarde_auto(self, nom: str) -> Path | None:
        """Copie horodatée dans `donnees/sauvegardes/` ; les plus anciennes au-delà de SAUVEGARDES_GARDEES sont effacées."""
        if self.dossier_sauvegardes is None:
            return None
        chemin = self.dossier_sauvegardes / f"{time.strftime('%Y%m%d-%H%M%S')}-{nom}.sqlite"
        self.base.sauvegarder(chemin)
        anciennes = sorted(self.dossier_sauvegardes.glob("*.sqlite"))[:-SAUVEGARDES_GARDEES]
        for a in anciennes:
            a.unlink(missing_ok=True)
        return chemin

    def sauvegardes(self) -> list[dict[str, Any]]:
        if self.dossier_sauvegardes is None or not self.dossier_sauvegardes.is_dir():
            return []
        return [{"nom": p.name, "taille": p.stat().st_size} for p in sorted(self.dossier_sauvegardes.glob("*.sqlite"), reverse=True)]

    def sauvegarde_enregistree(self, nom: str) -> bytes:
        if self.dossier_sauvegardes is None or nom not in {x["nom"] for x in self.sauvegardes()}:
            raise ErreurService(404, "sauvegarde inconnue")
        return (self.dossier_sauvegardes / nom).read_bytes()

    async def restaurer(self, contenu: bytes) -> dict[str, Any]:
        """Remplace la base par une sauvegarde ; l'état actuel est d'abord sauvegardé. Les parties sont recalculées
        à la demande et contrôlées par leurs empreintes."""
        if not contenu or len(contenu) > TAILLE_MAX_SAUVEGARDE:
            raise ErreurService(400, "fichier de sauvegarde vide ou trop volumineux")
        async with self.verrou_calcul:
            with tempfile.TemporaryDirectory() as d:
                source = Path(d) / "restauration.sqlite"
                source.write_bytes(contenu)
                try:
                    Base.controler_sauvegarde(source)
                except ValueError as exc:
                    raise ErreurService(400, str(exc)) from exc
                self.sauvegarde_auto("avant-restauration")
                self.base.restaurer(source)
            self.reprise()
            await self._calculer(moteur.w_oublier, None)
        self.notifier("etat")
        return self.etat_console()

    def renouveler_code(self, entreprise: str) -> dict[str, Any]:
        s = self.session()
        if self.base.equipe(s["id"], entreprise) is None:
            raise ErreurService(404, "équipe inconnue")
        self.base.cx.execute("UPDATE equipes SET code=? WHERE session_id=? AND entreprise=?", (nouveau_code(), s["id"], entreprise))
        self.notifier("etat", entreprise)
        return self.etat_console()

    def rapport_console(self, t: int, entreprise: str) -> Any:
        s = self.session()
        contenu = self.base.sortie(s["id"], t, entreprise)
        if contenu is None:
            raise ErreurService(404, "rapport absent")
        return {"equipe": contenu, "console": self.base.console_sortie(s["id"], t)}

    def manifeste(self) -> dict[str, Any]:
        """Manifeste rejouable par `acastrat rejouer` (périodes simulées)."""
        s = self.session()
        derniere = s["periode"] if s["statut"] in (SIMULEE, TERMINEE) else s["periode"] - 1
        historique = self.base.historique(s["id"], derniere)
        return {
            "format": FORMAT_MANIFESTE, "moteur": __version__, "graine": s["graine"], "periodes": derniere,
            "registre": s["registre"], "scenario": s["scenario"],
            "decisions": {str(h["periode"]): h["soumises"] for h in historique},
            "console": {str(h["periode"]): h["console"] for h in historique if h["console"]},
            "journal": {str(h["periode"]): h["journal"] for h in historique if h["journal"]},
            "empreintes": {"0": self.base.empreinte(s["id"], 0), **{str(h["periode"]): h["empreinte"] for h in historique}},
            "bots": json.loads(s["places"]),
        }
