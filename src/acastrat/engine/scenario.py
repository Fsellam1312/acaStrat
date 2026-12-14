"""Scénario de partie (`08-modele-de-donnees.md` §5).

Un scénario fixe le point de départ d'une partie : entreprises, marques de la
période 0, budget initial, décisions de la période 0 et surcharges du registre
(paramètres de classe S, E, T ou L ; les classes D et C ne se surchargent pas).
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from .canonique import empreinte
from .erreurs import ErreurRegistre, ErreurScenario
from .registre import Registre

MOTIF_ENTREPRISE = re.compile(r"^F([1-9])$")
MOTIF_MARQUE = re.compile(r"^(F[1-9])-([DC])-(\d{2})$")
CODE_MARCHE = {"D": "dialoq", "C": "codeq"}
SECTIONS = {"scenario", "surcharges", "justifications", "entreprises", "marques", "budget_initial", "decisions_initiales"}


@dataclasses.dataclass(frozen=True)
class Entreprise:
    id: str
    nom: str
    parc_initial: tuple[Mapping[str, float], ...] = ()  # lots {capacite (UC / an), periode_achat (≤ 0)}


@dataclasses.dataclass(frozen=True)
class MarqueInitiale:
    id: str
    entreprise: str
    marche: str
    nom: str
    attributs: Mapping[str, float]  # valeurs physiques, dans la plage de chaque attribut
    notoriete: Mapping[str, float]  # segment du marché -> notoriété initiale
    intensite_base: float = 0.0  # I^0 : UC par siège-année pour 100 000 premiers sièges (M07 §4.1)
    sieges_cumules: float = 0.0  # sièges cumulés servis avant la période 1 (courbe d'expérience)


@dataclasses.dataclass(frozen=True)
class Scenario:
    identifiant: str
    version: str
    description: str
    version_registre: str
    entreprises: tuple[Entreprise, ...]
    marques: tuple[MarqueInitiale, ...]
    budget_initial: Mapping[str, float]  # entreprise -> euros
    decisions_initiales: Mapping[str, Any]  # entreprise -> jeu de décisions brut de la période 0
    surcharges: Mapping[str, Any]
    justifications: Mapping[str, str]
    brut: Mapping[str, Any] = dataclasses.field(repr=False, compare=False)

    @property
    def empreinte(self) -> str:
        return empreinte(self.brut)

    def ids_entreprises(self) -> list[str]:
        return [e.id for e in self.entreprises]

    def marques_de(self, entreprise: str) -> dict[str, str]:
        return {m.id: m.marche for m in self.marques if m.entreprise == entreprise}

    def registre(self, base: Registre) -> Registre:
        """Registre de la partie : registre de base + surcharges du scénario."""
        if str(base.version) != str(self.version_registre):
            raise ErreurScenario(
                f"le scénario vise le registre {self.version_registre}, le registre chargé est en version {base.version}"
            )
        try:
            return base.avec_surcharges(self.surcharges, self.justifications)
        except ErreurRegistre as exc:
            raise ErreurScenario(f"surcharges invalides : {exc}") from exc


def _exiger(condition: bool, message: str) -> None:
    if not condition:
        raise ErreurScenario(message)


def _attributs(brut: Any, marche: str, registre: Registre, chemin: str) -> dict[str, float]:
    definitions = registre.monde["marches"][marche]["attributs"]
    _exiger(isinstance(brut, Mapping) and set(brut) == set(definitions),
            f"{chemin}.attributs : valeurs attendues pour {', '.join(definitions)}")
    sortie = {}
    for k, d in definitions.items():
        v = brut[k]
        bas, haut = d["plage"]
        _exiger(isinstance(v, (int, float)) and not isinstance(v, bool) and bas <= v <= haut,
                f"{chemin}.attributs.{k} : {v!r} hors de la plage [{bas}, {haut}]")
        sortie[k] = float(v)
    return sortie


def _notoriete(brut: Any, marche: str, registre: Registre, chemin: str) -> dict[str, float]:
    segments = list(registre.monde["marches"][marche]["segments"])
    if isinstance(brut, Mapping):
        _exiger(set(brut) == set(segments), f"{chemin}.notoriete : une valeur par segment ({', '.join(segments)})")
        valeurs = {s: brut[s] for s in segments}
    else:
        valeurs = {s: brut for s in segments}
    for s, v in valeurs.items():
        _exiger(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1,
                f"{chemin}.notoriete.{s} : proportion entre 0 et 1 attendue")
    return {s: float(v) for s, v in valeurs.items()}


def _positif(valeur: Any, chemin: str, strict: bool = False) -> float:
    ok = isinstance(valeur, (int, float)) and not isinstance(valeur, bool) and (valeur > 0 if strict else valeur >= 0)
    _exiger(ok, f"{chemin} : nombre {'strictement ' if strict else ''}positif attendu")
    return float(valeur)


def _parc(brut: Any, entreprise: str) -> tuple[dict[str, float], ...]:
    if brut is None:
        return ()
    _exiger(isinstance(brut, list), f"{entreprise}.parc_initial : liste de lots attendue")
    lots = []
    for i, lot in enumerate(brut):
        chemin = f"{entreprise}.parc_initial[{i}]"
        _exiger(isinstance(lot, Mapping) and set(lot) == {"capacite", "periode_achat"}, f"{chemin} : champs capacite et periode_achat attendus")
        periode = lot["periode_achat"]
        _exiger(isinstance(periode, int) and not isinstance(periode, bool) and -2 <= periode <= 0, f"{chemin}.periode_achat : entier entre −2 et 0")
        lots.append({"capacite": _positif(lot["capacite"], f"{chemin}.capacite", strict=True), "periode_achat": periode})
    return tuple(lots)


def depuis_dict(brut: Mapping[str, Any], registre: Registre) -> Scenario:
    """Construit et valide un scénario. `registre` : registre de base (avant surcharges)."""
    _exiger(isinstance(brut, Mapping), "le scénario doit être un dictionnaire")
    # Les sections dont le nom commence par « _ » servent de modèles (ancres YAML) et sont ignorées.
    brut = {k: v for k, v in brut.items() if not str(k).startswith("_")}
    inconnues = set(brut) - SECTIONS
    _exiger(not inconnues, f"section(s) inconnue(s) : {', '.join(sorted(inconnues))}")
    tete = brut.get("scenario") or {}
    for cle in ("identifiant", "version", "version_registre"):
        _exiger(cle in tete, f"scenario.{cle} manquant")

    # -- entreprises ------------------------------------------------------------------
    entreprises_brut = brut.get("entreprises") or []
    p_nb = registre.parametre("partie.nb_entreprises")
    bas, haut = p_nb.bornes or (1, 9)
    _exiger(bas <= len(entreprises_brut) <= haut, f"il faut entre {bas:g} et {haut:g} entreprises ({len(entreprises_brut)} déclarées)")
    entreprises = []
    for i, e in enumerate(entreprises_brut, start=1):
        _exiger(isinstance(e, Mapping) and e.get("id") == f"F{i}", f"entreprises[{i - 1}] : identifiant attendu F{i}")
        entreprises.append(Entreprise(id=e["id"], nom=str(e.get("nom", e["id"])), parc_initial=_parc(e.get("parc_initial"), e["id"])))
    ids = {e.id for e in entreprises}

    # -- marques ----------------------------------------------------------------------
    max_par_marche = registre.valeur("partie.max_marques_par_marche")
    marques, vues, compte = [], set(), {}
    for i, m in enumerate(brut.get("marques") or []):
        _exiger(isinstance(m, Mapping), f"marques[{i}] : dictionnaire attendu")
        mo = MOTIF_MARQUE.match(str(m.get("id", "")))
        _exiger(mo is not None, f"marques[{i}] : identifiant {m.get('id')!r} invalide (format F1-D-01)")
        entreprise, code, _n = mo.groups()
        _exiger(entreprise in ids, f"marques[{i}] : entreprise inconnue {entreprise}")
        _exiger(m["id"] not in vues, f"marques[{i}] : identifiant {m['id']} en double")
        marche = CODE_MARCHE[code]
        _exiger(m.get("marche", marche) == marche, f"marques[{i}] : le code {code} désigne le marché {marche}")
        _exiger(marche in registre.monde["marches"], f"marques[{i}] : marché inconnu {marche}")
        vues.add(m["id"])
        compte[(entreprise, marche)] = compte.get((entreprise, marche), 0) + 1
        _exiger(compte[(entreprise, marche)] <= max_par_marche, f"{entreprise} : plus de {max_par_marche} marques sur {marche}")
        marques.append(
            MarqueInitiale(
                id=m["id"], entreprise=entreprise, marche=marche, nom=str(m.get("nom", m["id"])),
                attributs=_attributs(m.get("attributs"), marche, registre, f"marques[{i}]"),
                notoriete=_notoriete(m.get("notoriete"), marche, registre, f"marques[{i}]"),
                intensite_base=_positif(m.get("intensite_base"), f"marques[{i}].intensite_base", strict=True),
                sieges_cumules=_positif(m.get("sieges_cumules", 0), f"marques[{i}].sieges_cumules"),
            )
        )
    for e in entreprises:
        _exiger(any(m.entreprise == e.id for m in marques), f"{e.id} n'a aucune marque en période 0")

    # -- budget initial ---------------------------------------------------------------
    b = brut.get("budget_initial")
    if isinstance(b, Mapping):
        _exiger(set(b) == ids, "budget_initial : un montant par entreprise est attendu")
        budget = {f: b[f] for f in sorted(ids)}
    else:
        budget = {f: b for f in sorted(ids)}
    for f, v in budget.items():
        _exiger(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0, f"budget_initial de {f} invalide")
    budget = {f: float(v) for f, v in budget.items()}

    # -- décisions de la période 0 ----------------------------------------------------------
    decisions = brut.get("decisions_initiales") or {}
    _exiger(isinstance(decisions, Mapping) and set(decisions) == ids, "decisions_initiales : un jeu par entreprise est attendu")

    surcharges = dict(brut.get("surcharges") or {})
    justifications = {k: str(v) for k, v in (brut.get("justifications") or {}).items()}
    return Scenario(
        identifiant=str(tete["identifiant"]),
        version=str(tete["version"]),
        description=str(tete.get("description", "")),
        version_registre=str(tete["version_registre"]),
        entreprises=tuple(entreprises),
        marques=tuple(marques),
        budget_initial=budget,
        decisions_initiales={f: decisions[f] for f in sorted(ids)},
        surcharges=surcharges,
        justifications=justifications,
        brut=brut,
    )


def charger(chemin: str | Path, registre: Registre) -> Scenario:
    try:
        brut = yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ErreurScenario(f"scénario illisible : {exc}") from exc
    return depuis_dict(brut, registre)
