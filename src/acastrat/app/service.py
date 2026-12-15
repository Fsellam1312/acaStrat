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
import json
import math
import secrets
from collections.abc import Callable, Mapping
from concurrent.futures import Executor
from pathlib import Path
from typing import Any

import yaml

from .. import __version__
from ..engine.erreurs import ErreurMoteur
from ..outils.tournoi import lire_place
from . import moteur
from .base import Base
from .securite import nouveau_code

OUVERTE, CALCUL, SIMULEE, TERMINEE = "ouverte", "calcul", "simulee", "terminee"
FORMAT_MANIFESTE = 1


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
    async def creer_session(self, nom: str, scenario: str, nb_periodes: int, places: Mapping[str, str], graine: int | None) -> dict[str, Any]:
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
            except (ErreurMoteur, ErreurService) as exc:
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
        return self.etat_console()

    def reprise(self) -> None:
        """Au démarrage : une clôture interrompue (arrêt brutal) n'a rien écrit ; la période redevient ouverte."""
        with self.base.transaction() as cx:
            cx.execute("DELETE FROM sessions WHERE statut=? AND active=0 AND publiee=0", (CALCUL,))
            cx.execute("UPDATE sessions SET statut=? WHERE statut=?", (OUVERTE, CALCUL))

    def _ouvrir(self, cx: Any, sid: int, periode: int, formulaires: Mapping[str, Any]) -> None:
        for f, form in formulaires.items():
            self.base.ecrire_brouillon(sid, f, periode, form["defaut"], None, 0, False, None)

    # -- équipe ------------------------------------------------------------------------------------
    def etat_equipe(self, s: Any, entreprise: str) -> dict[str, Any]:
        e = self.base.equipe(s["id"], entreprise)
        b = self.base.brouillon(s["id"], entreprise, s["periode"])
        return {"session": s["nom"], "entreprise": entreprise, "nom_entreprise": e["nom"], "periode": s["periode"],
                "statut": s["statut"], "nb_periodes": s["nb_periodes"], "publiee": s["publiee"],
                "soumis": bool(b and b["soumis"])}

    def formulaire(self, s: Any, entreprise: str) -> dict[str, Any]:
        t = s["periode"]
        aide = self.base.formulaire(s["id"], t, entreprise)
        b = self.base.brouillon(s["id"], entreprise, t)
        if aide is None or b is None:
            raise ErreurService(404, "aucun formulaire pour cette période")
        return {"periode": t, "modifiable": s["statut"] == OUVERTE, "aide": aide, **b}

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
                            "publiee": s["publiee"], "statut": s["statut"], "places": json.loads(s["places"])},
                "equipes": equipes, "console": self.base.console(s["id"], t), "scenarios": self.scenarios()}

    async def cloturer(self) -> dict[str, Any]:
        async with self.verrou_calcul:
            s = self.session()
            if s["statut"] not in (OUVERTE, CALCUL):
                raise ErreurService(409, f"période {s['periode']} : statut « {s['statut']} », rien à clôturer")
            sid, t = s["id"], s["periode"]
            self.base.cx.execute("UPDATE sessions SET statut=? WHERE id=?", (CALCUL, sid))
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
                raise ErreurService(409, f"la simulation a échoué : {exc}") from exc
            r["console"]["brouillons_refuses"] = rejetes
            with self.base.transaction() as cx:
                self.base.ecrire_resultats(cx, sid, t, r)
                cx.execute("UPDATE sessions SET statut=? WHERE id=?", (SIMULEE, sid))
        return self.etat_console()

    def rouvrir(self) -> dict[str, Any]:
        s = self.session()
        if s["statut"] not in (SIMULEE, CALCUL):
            raise ErreurService(409, "seule une période clôturée et non publiée peut être rouverte")
        with self.base.transaction() as cx:
            self.base.effacer_periode(cx, s["id"], s["periode"])
            cx.execute("UPDATE sessions SET statut=? WHERE id=?", (OUVERTE, s["id"]))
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
        return self.etat_console()

    def ajouter_action(self, action: Any) -> dict[str, Any]:
        s = self.session()
        if s["statut"] != OUVERTE:
            raise ErreurService(423, "les actions de console se saisissent pendant que la période est ouverte")
        if not isinstance(action, dict) or "type" not in action:
            raise ErreurService(400, "action attendue : objet avec un champ « type » (pret, evenement…)")
        self.base.ajouter_action(s["id"], s["periode"], action)
        return self.etat_console()

    def renouveler_code(self, entreprise: str) -> dict[str, Any]:
        s = self.session()
        if self.base.equipe(s["id"], entreprise) is None:
            raise ErreurService(404, "équipe inconnue")
        self.base.cx.execute("UPDATE equipes SET code=? WHERE session_id=? AND entreprise=?", (nouveau_code(), s["id"], entreprise))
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
