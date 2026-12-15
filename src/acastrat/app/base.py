"""Persistance SQLite (ADR-003, ADR-004).

Une seule connexion, utilisée par la boucle du serveur : les écritures sont donc sérialisées (écrivain unique).
Mode WAL, synchronisation `FULL` : la base survit à un arrêt brutal. Les **décisions** soumises au moteur (bots
compris), les actions de console et le journal sont la source de vérité ; les sorties d'équipe et les formulaires
sont des résultats calculés, conservés pour être servis sans recalcul, et l'empreinte de chaque état permet de
vérifier qu'un recalcul (après redémarrage) redonne la même partie.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

VERSION_SCHEMA = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS parametres (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    nom TEXT NOT NULL,
    scenario TEXT NOT NULL,          -- texte YAML du scénario
    registre TEXT NOT NULL,          -- texte YAML du registre
    graine INTEGER NOT NULL,
    nb_periodes INTEGER NOT NULL,
    places TEXT NOT NULL,            -- JSON : entreprise -> "humain" | "volume:normal" | …
    periode INTEGER NOT NULL,        -- période en cours de décision (ou dernière, partie terminée)
    publiee INTEGER NOT NULL,        -- dernière période publiée
    statut TEXT NOT NULL,            -- ouverte | calcul | simulee | terminee
    active INTEGER NOT NULL,
    cree_le TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS equipes (
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    entreprise TEXT NOT NULL,
    nom TEXT NOT NULL,
    code TEXT NOT NULL UNIQUE,
    PRIMARY KEY (session_id, entreprise)
);
CREATE TABLE IF NOT EXISTS brouillons (
    session_id INTEGER NOT NULL,
    entreprise TEXT NOT NULL,
    periode INTEGER NOT NULL,
    decisions TEXT NOT NULL,
    journal TEXT,
    version INTEGER NOT NULL,
    soumis INTEGER NOT NULL DEFAULT 0,
    auteur TEXT,
    modifie_le TEXT,
    PRIMARY KEY (session_id, entreprise, periode)
);
CREATE TABLE IF NOT EXISTS soumises (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    entreprise TEXT NOT NULL,
    decisions TEXT NOT NULL,
    origine TEXT NOT NULL,           -- equipe | bot
    PRIMARY KEY (session_id, periode, entreprise)
);
CREATE TABLE IF NOT EXISTS journaux (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    entreprise TEXT NOT NULL,
    contenu TEXT NOT NULL,
    PRIMARY KEY (session_id, periode, entreprise)
);
CREATE TABLE IF NOT EXISTS console (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    rang INTEGER NOT NULL,
    action TEXT NOT NULL,
    PRIMARY KEY (session_id, periode, rang)
);
CREATE TABLE IF NOT EXISTS empreintes (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    empreinte TEXT NOT NULL,
    PRIMARY KEY (session_id, periode)
);
CREATE TABLE IF NOT EXISTS sorties (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    entreprise TEXT NOT NULL,
    contenu TEXT NOT NULL,           -- ce que reçoit l'équipe (vue 𝓘_{F,t})
    PRIMARY KEY (session_id, periode, entreprise)
);
CREATE TABLE IF NOT EXISTS formulaires (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    entreprise TEXT NOT NULL,
    contenu TEXT NOT NULL,           -- aide du formulaire (budget, prix minimal, règles…)
    PRIMARY KEY (session_id, periode, entreprise)
);
CREATE TABLE IF NOT EXISTS console_sorties (
    session_id INTEGER NOT NULL,
    periode INTEGER NOT NULL,
    contenu TEXT NOT NULL,           -- réservé à l'enseignant : raisonnement des bots, rejets, décomposition exacte
    PRIMARY KEY (session_id, periode)
);
"""


def _j(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False)


class Base:
    def __init__(self, chemin: Path | str):
        self.chemin = str(chemin)
        if self.chemin != ":memory:":
            Path(self.chemin).parent.mkdir(parents=True, exist_ok=True)
        self.cx = sqlite3.connect(self.chemin, isolation_level=None, check_same_thread=False)
        self.cx.row_factory = sqlite3.Row
        self.cx.execute("PRAGMA journal_mode=WAL")
        self.cx.execute("PRAGMA synchronous=FULL")
        self.cx.execute("PRAGMA foreign_keys=ON")
        self.cx.executescript(SCHEMA)
        self.cx.execute(f"PRAGMA user_version={VERSION_SCHEMA}")

    def fermer(self) -> None:
        self.cx.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        self.cx.execute("BEGIN IMMEDIATE")
        try:
            yield self.cx
        except BaseException:
            self.cx.execute("ROLLBACK")
            raise
        self.cx.execute("COMMIT")

    # -- paramètres ------------------------------------------------------------------
    def parametre(self, cle: str) -> str | None:
        r = self.cx.execute("SELECT valeur FROM parametres WHERE cle=?", (cle,)).fetchone()
        return None if r is None else r["valeur"]

    def definir_parametre(self, cle: str, valeur: str) -> None:
        self.cx.execute("INSERT INTO parametres(cle, valeur) VALUES(?, ?) ON CONFLICT(cle) DO UPDATE SET valeur=excluded.valeur",
                        (cle, valeur))

    # -- sessions ----------------------------------------------------------------------
    def session_active(self) -> sqlite3.Row | None:
        return self.cx.execute("SELECT * FROM sessions WHERE active=1 ORDER BY id DESC LIMIT 1").fetchone()

    def session(self, session_id: int) -> sqlite3.Row | None:
        return self.cx.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()

    def equipes(self, session_id: int) -> list[sqlite3.Row]:
        return self.cx.execute("SELECT * FROM equipes WHERE session_id=? ORDER BY entreprise", (session_id,)).fetchall()

    def equipe_par_code(self, code: str) -> sqlite3.Row | None:
        return self.cx.execute(
            "SELECT e.* FROM equipes e JOIN sessions s ON s.id=e.session_id WHERE e.code=? AND s.active=1", (code,)).fetchone()

    def equipe(self, session_id: int, entreprise: str) -> sqlite3.Row | None:
        return self.cx.execute("SELECT * FROM equipes WHERE session_id=? AND entreprise=?", (session_id, entreprise)).fetchone()

    # -- brouillons ----------------------------------------------------------------------
    def brouillon(self, session_id: int, entreprise: str, periode: int) -> dict[str, Any] | None:
        r = self.cx.execute("SELECT * FROM brouillons WHERE session_id=? AND entreprise=? AND periode=?",
                            (session_id, entreprise, periode)).fetchone()
        if r is None:
            return None
        return {"decisions": json.loads(r["decisions"]), "journal": json.loads(r["journal"]) if r["journal"] else None,
                "version": r["version"], "soumis": bool(r["soumis"]), "auteur": r["auteur"], "modifie_le": r["modifie_le"]}

    def brouillons(self, session_id: int, periode: int) -> dict[str, dict[str, Any]]:
        return {r["entreprise"]: self.brouillon(session_id, r["entreprise"], periode)
                for r in self.cx.execute("SELECT entreprise FROM brouillons WHERE session_id=? AND periode=?", (session_id, periode))}

    def ecrire_brouillon(self, session_id: int, entreprise: str, periode: int, decisions: Any, journal: Any, version: int,
                         soumis: bool, auteur: str | None) -> None:
        self.cx.execute(
            "INSERT INTO brouillons(session_id, entreprise, periode, decisions, journal, version, soumis, auteur, modifie_le) "
            "VALUES(?,?,?,?,?,?,?,?,datetime('now')) ON CONFLICT(session_id, entreprise, periode) DO UPDATE SET "
            "decisions=excluded.decisions, journal=excluded.journal, version=excluded.version, soumis=excluded.soumis, "
            "auteur=excluded.auteur, modifie_le=excluded.modifie_le",
            (session_id, entreprise, periode, _j(decisions), None if journal is None else _j(journal), version, int(soumis), auteur))

    # -- source de vérité : décisions, journal, console, empreintes ----------------------------
    def historique(self, session_id: int, jusqua: int) -> list[dict[str, Any]]:
        """Périodes 1..jusqua : décisions soumises au moteur, journal, actions de console, empreinte."""
        sortie = []
        for t in range(1, jusqua + 1):
            soumises = {r["entreprise"]: json.loads(r["decisions"]) for r in self.cx.execute(
                "SELECT entreprise, decisions FROM soumises WHERE session_id=? AND periode=?", (session_id, t))}
            journal = {r["entreprise"]: json.loads(r["contenu"]) for r in self.cx.execute(
                "SELECT entreprise, contenu FROM journaux WHERE session_id=? AND periode=?", (session_id, t))}
            sortie.append({"periode": t, "soumises": soumises, "journal": journal, "console": self.console(session_id, t),
                           "empreinte": self.empreinte(session_id, t)})
        return sortie

    def console(self, session_id: int, periode: int) -> list[Any]:
        return [json.loads(r["action"]) for r in self.cx.execute(
            "SELECT action FROM console WHERE session_id=? AND periode=? ORDER BY rang", (session_id, periode))]

    def ajouter_action(self, session_id: int, periode: int, action: Mapping[str, Any]) -> None:
        rang = self.cx.execute("SELECT COALESCE(MAX(rang), -1) + 1 FROM console WHERE session_id=? AND periode=?",
                               (session_id, periode)).fetchone()[0]
        self.cx.execute("INSERT INTO console(session_id, periode, rang, action) VALUES(?,?,?,?)", (session_id, periode, rang, _j(action)))

    def retirer_action(self, session_id: int, periode: int, rang: int) -> int:
        return self.cx.execute("DELETE FROM console WHERE session_id=? AND periode=? AND rang=?", (session_id, periode, rang)).rowcount

    def empreinte(self, session_id: int, periode: int) -> str | None:
        r = self.cx.execute("SELECT empreinte FROM empreintes WHERE session_id=? AND periode=?", (session_id, periode)).fetchone()
        return None if r is None else r["empreinte"]

    # -- résultats calculés ----------------------------------------------------------------------
    def sortie(self, session_id: int, periode: int, entreprise: str) -> Any:
        r = self.cx.execute("SELECT contenu FROM sorties WHERE session_id=? AND periode=? AND entreprise=?",
                            (session_id, periode, entreprise)).fetchone()
        return None if r is None else json.loads(r["contenu"])

    def formulaire(self, session_id: int, periode: int, entreprise: str) -> Any:
        r = self.cx.execute("SELECT contenu FROM formulaires WHERE session_id=? AND periode=? AND entreprise=?",
                            (session_id, periode, entreprise)).fetchone()
        return None if r is None else json.loads(r["contenu"])

    def console_sortie(self, session_id: int, periode: int) -> Any:
        r = self.cx.execute("SELECT contenu FROM console_sorties WHERE session_id=? AND periode=?", (session_id, periode)).fetchone()
        return None if r is None else json.loads(r["contenu"])

    def ecrire_resultats(self, cx: sqlite3.Connection, session_id: int, periode: int, r: Mapping[str, Any]) -> None:
        """Résultat d'une période (initialisation ou clôture), dans la transaction de l'appelant."""
        cx.execute("INSERT OR REPLACE INTO empreintes VALUES(?,?,?)", (session_id, periode, r["empreinte"]))
        for f, d in (r.get("soumises") or {}).items():
            cx.execute("INSERT OR REPLACE INTO soumises VALUES(?,?,?,?,?)", (session_id, periode, f, _j(d), r["origines"][f]))
        for f, j in (r.get("journal") or {}).items():
            cx.execute("INSERT OR REPLACE INTO journaux VALUES(?,?,?,?)", (session_id, periode, f, _j(j)))
        for f, c in r["sorties"].items():
            cx.execute("INSERT OR REPLACE INTO sorties VALUES(?,?,?,?)", (session_id, periode, f, _j(c)))
        for f, c in (r.get("formulaires") or {}).items():
            cx.execute("INSERT OR REPLACE INTO formulaires VALUES(?,?,?,?)", (session_id, periode + 1, f, _j(c)))
        cx.execute("INSERT OR REPLACE INTO console_sorties VALUES(?,?,?)", (session_id, periode, _j(r.get("console") or {})))

    def effacer_periode(self, cx: sqlite3.Connection, session_id: int, periode: int) -> None:
        """Annule les résultats d'une période simulée mais non publiée (réouverture)."""
        for table in ("empreintes", "soumises", "journaux", "sorties", "console_sorties"):
            cx.execute(f"DELETE FROM {table} WHERE session_id=? AND periode=?", (session_id, periode))
        cx.execute("DELETE FROM formulaires WHERE session_id=? AND periode=?", (session_id, periode + 1))

    # -- sauvegarde et restauration ------------------------------------------------------------------
    def sauvegarder(self, destination: Path | str) -> None:
        """Copie cohérente de la base (API de sauvegarde de SQLite), même pendant que le serveur tourne."""
        Path(destination).parent.mkdir(parents=True, exist_ok=True)
        cible = sqlite3.connect(str(destination))
        try:
            self.cx.backup(cible)
        finally:
            cible.close()

    @staticmethod
    def controler_sauvegarde(source: Path | str) -> None:
        """Vérifie qu'un fichier est une base acaStrat lisible (sinon ValueError)."""
        with open(source, "rb") as f:
            if f.read(16) != b"SQLite format 3\x00":
                raise ValueError("ce fichier n'est pas une sauvegarde acaStrat (base SQLite attendue)")
        cx = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
        try:
            version = cx.execute("PRAGMA user_version").fetchone()[0]
            tables = {r[0] for r in cx.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if cx.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("sauvegarde endommagée (contrôle d'intégrité en échec)")
        except sqlite3.DatabaseError as exc:
            raise ValueError(f"sauvegarde illisible : {exc}") from exc
        finally:
            cx.close()
        if not {"sessions", "equipes", "soumises", "empreintes"} <= tables:
            raise ValueError("ce fichier n'est pas une sauvegarde acaStrat (tables manquantes)")
        if version > VERSION_SCHEMA:
            raise ValueError("sauvegarde créée par une version plus récente d'acaStrat")

    def restaurer(self, source: Path | str, garder: tuple[str, ...] = ("secret", "mot_de_passe")) -> None:
        """Remplace tout le contenu de la base par celui de `source` ; les paramètres `garder` du poste sont conservés
        (le mot de passe de la console et le secret de signature restent ceux de ce poste)."""
        self.controler_sauvegarde(source)
        conserves = {k: self.parametre(k) for k in garder}
        src = sqlite3.connect(str(source))
        try:
            src.backup(self.cx)
        finally:
            src.close()
        self.cx.executescript(SCHEMA)
        for k, v in conserves.items():
            if v is not None:
                self.definir_parametre(k, v)
