"""Schéma et normalisation d'un jeu de décisions (GDD §7, `08-modele-de-donnees.md` §4.1).

`normaliser` vérifie la structure et les bornes élémentaires, complète les
formulaires facultatifs et renvoie un dictionnaire canonique. Les règles qui
dépendent de l'état (écrêtage des prix, budget) relèvent de l'étape 0.
Les formulaires portefeuille et R&D complets arrivent avec l'incrément E6.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..erreurs import ErreurDecision
from ..registre import Registre

FORMULAIRES = ("portefeuille", "rd", "estimations_immediates", "mix", "force_commerciale", "capacite", "initiatives", "etudes")
ETUDES = tuple(f"E{i}" for i in range(1, 15))
ETUDES_RENFORCABLES = frozenset({"E1", "E2", "E5", "E7"})
TOLERANCE_REPARTITION = 1e-9


def _nombre(x: Any, chemin: str, minimum: float | None = 0.0, maximum: float | None = None, entier: bool = False) -> float | int:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ErreurDecision(chemin, "un nombre est attendu")
    if x != x or x in (float("inf"), float("-inf")):
        raise ErreurDecision(chemin, "nombre non fini")
    if entier:
        if isinstance(x, float) and not x.is_integer():
            raise ErreurDecision(chemin, "un nombre entier est attendu")
        x = int(x)
    if minimum is not None and x < minimum:
        raise ErreurDecision(chemin, f"doit être ≥ {minimum}")
    if maximum is not None and x > maximum:
        raise ErreurDecision(chemin, f"doit être ≤ {maximum}")
    return x


def _cles(d: Any, autorisees: set[str], chemin: str) -> Mapping[str, Any]:
    if not isinstance(d, Mapping):
        raise ErreurDecision(chemin, "un dictionnaire est attendu")
    inconnues = set(d) - autorisees
    if inconnues:
        raise ErreurDecision(chemin, f"champ(s) inconnu(s) : {', '.join(sorted(map(str, inconnues)))}")
    return d


def _repartition(d: Any, autorisees: list[str], chemin: str, obligatoire: bool) -> dict[str, float]:
    if not d:
        if obligatoire:
            raise ErreurDecision(chemin, "répartition obligatoire quand le budget est positif")
        return {}
    _cles(d, set(autorisees), chemin)
    sortie = {k: float(_nombre(v, f"{chemin}.{k}", 0.0, 1.0)) for k, v in sorted(d.items())}
    if abs(sum(sortie.values()) - 1.0) > TOLERANCE_REPARTITION:
        raise ErreurDecision(chemin, "la répartition doit totaliser 100 %")
    return sortie


def _objectifs(brut: Any, marche: Mapping[str, Any], max_dims: int, chemin: str) -> list[dict[str, Any]]:
    """Objectifs perceptuels : au plus `max_dims` dimensions distinctes, attribut (cible 1–7) ou axe de la carte (−10 à +10)."""
    if not isinstance(brut, list) or len(brut) > max_dims:
        raise ErreurDecision(chemin, f"au plus {max_dims} dimensions")
    attributs, axes = set(marche["attributs"]), set(marche["axes_carte"])
    sortie, vues = [], set()
    for i, o in enumerate(brut):
        c = f"{chemin}[{i}]"
        o = _cles(o, {"dimension", "cible"}, c)
        dim = o.get("dimension")
        if dim not in attributs | axes:
            raise ErreurDecision(f"{c}.dimension", f"dimension inconnue : {dim!r} (attributs : {', '.join(sorted(attributs))} ; axes : {', '.join(sorted(axes))})")
        if dim in vues:
            raise ErreurDecision(f"{c}.dimension", "dimension visée deux fois")
        vues.add(dim)
        bas, haut = (1.0, 7.0) if dim in attributs else (-10.0, 10.0)
        sortie.append({"dimension": dim, "cible": float(_nombre(o.get("cible"), f"{c}.cible", bas, haut))})
    return sortie


def normaliser(brut: Mapping[str, Any] | None, entreprise: str, marques: Mapping[str, str], registre: Registre) -> dict[str, Any]:
    """Normalise le jeu de décisions de `entreprise`.

    `marques` : identifiant -> marché, pour les marques actives de l'entreprise.
    """
    brut = brut or {}
    _cles(brut, set(FORMULAIRES) | {"entreprise", "periode"}, "decisions")
    if brut.get("entreprise", entreprise) != entreprise:
        raise ErreurDecision("decisions.entreprise", f"ce jeu de décisions n'appartient pas à {entreprise}")
    monde = registre.monde
    categories_media = list(monde["categories_media"])
    part_recherche_max = registre.valeur("m03.part_recherche_max")
    max_dims = registre.valeur("partie.max_dimensions_objectif_perceptuel")

    # -- mix ---------------------------------------------------------------------
    mix_brut = _cles(brut.get("mix", {}), set(marques), "mix")
    mix: dict[str, Any] = {}
    for m in sorted(marques):
        chemin = f"mix.{m}"
        if m not in mix_brut:
            raise ErreurDecision(chemin, "décisions de mix manquantes pour cette marque")
        d = _cles(mix_brut[m], {"prix", "plan_capacite", "pub", "objectifs_perceptuels"}, chemin)
        pub = _cles(d.get("pub", {}), {"budget", "part_recherche", "segments", "medias"}, f"{chemin}.pub")
        budget = float(_nombre(pub.get("budget", 0.0), f"{chemin}.pub.budget"))
        segments_marche = list(monde["marches"][marques[m]]["segments"])
        objectifs = _objectifs(d.get("objectifs_perceptuels", []), monde["marches"][marques[m]], max_dims, f"{chemin}.objectifs_perceptuels")
        mix[m] = {
            "prix": float(_nombre(d.get("prix"), f"{chemin}.prix", 0.01)),
            "plan_capacite": int(_nombre(d.get("plan_capacite", 0), f"{chemin}.plan_capacite", 0, entier=True)),
            "pub": {
                "budget": budget,
                "part_recherche": float(_nombre(pub.get("part_recherche", 0.0), f"{chemin}.pub.part_recherche", 0.0, part_recherche_max)),
                "segments": _repartition(pub.get("segments"), segments_marche, f"{chemin}.pub.segments", budget > 0),
                "medias": _repartition(pub.get("medias"), categories_media, f"{chemin}.pub.medias", budget > 0),
            },
            "objectifs_perceptuels": objectifs,
        }

    # -- force commerciale -----------------------------------------------------------
    fc_brut = _cles(brut.get("force_commerciale", {}), set(marques), "force_commerciale")
    champs_fc = {"etp_grands_comptes", "etp_integrateurs", "budget_app", "budget_direct"}
    force_commerciale = {}
    for m in sorted(marques):
        chemin = f"force_commerciale.{m}"
        d = _cles(fc_brut.get(m, {}), champs_fc, chemin)
        force_commerciale[m] = {
            "etp_grands_comptes": int(_nombre(d.get("etp_grands_comptes", 0), f"{chemin}.etp_grands_comptes", 0, entier=True)),
            "etp_integrateurs": int(_nombre(d.get("etp_integrateurs", 0), f"{chemin}.etp_integrateurs", 0, entier=True)),
            "budget_app": float(_nombre(d.get("budget_app", 0.0), f"{chemin}.budget_app")),
            "budget_direct": float(_nombre(d.get("budget_direct", 0.0), f"{chemin}.budget_direct")),
        }

    # -- capacité ----------------------------------------------------------------------
    cap = _cles(brut.get("capacite", {}), {"achat_parc_uc", "priorite"}, "capacite")
    priorite = list(cap.get("priorite", []))
    if set(priorite) - set(marques) or len(set(priorite)) != len(priorite):
        raise ErreurDecision("capacite.priorite", "liste de marques de l'entreprise, sans doublon")
    capacite = {"achat_parc_uc": float(_nombre(cap.get("achat_parc_uc", 0.0), "capacite.achat_parc_uc")), "priorite": priorite}

    # -- initiatives -------------------------------------------------------------------
    types_initiatives = {k.split(".")[-1] for k in registre.cles() if k.startswith("m03.initiatives.")} - {"couts"}
    initiatives_brut = brut.get("initiatives", [])
    if not isinstance(initiatives_brut, list) or len(initiatives_brut) > registre.valeur("partie.max_initiatives"):
        raise ErreurDecision("initiatives", f"au plus {registre.valeur('partie.max_initiatives')} initiatives")
    initiatives = []
    for i, ini in enumerate(initiatives_brut):
        chemin = f"initiatives[{i}]"
        ini = _cles(ini, {"type", "marque"}, chemin)
        if ini.get("type") not in types_initiatives:
            raise ErreurDecision(f"{chemin}.type", f"initiative inconnue : {ini.get('type')!r}")
        if ini.get("marque") not in marques:
            raise ErreurDecision(f"{chemin}.marque", "marque inconnue pour cette entreprise")
        initiatives.append({"type": ini["type"], "marque": ini["marque"]})

    # -- études ------------------------------------------------------------------------
    etudes = []
    vues = set()
    for i, et in enumerate(brut.get("etudes", []) or []):
        chemin = f"etudes[{i}]"
        et = _cles(et, {"type", "marche", "renforce"}, chemin)
        if et.get("type") not in ETUDES:
            raise ErreurDecision(f"{chemin}.type", f"étude inconnue : {et.get('type')!r}")
        if et.get("marche") not in monde["marches"]:
            raise ErreurDecision(f"{chemin}.marche", f"marché inconnu : {et.get('marche')!r}")
        renforce = bool(et.get("renforce", False))
        if renforce and et["type"] not in ETUDES_RENFORCABLES:
            raise ErreurDecision(f"{chemin}.renforce", "échantillon renforcé disponible pour E1, E2, E5 et E7 seulement")
        cle = (et["type"], et["marche"], renforce)
        if cle in vues:
            raise ErreurDecision(chemin, "étude commandée deux fois")
        vues.add(cle)
        etudes.append({"type": et["type"], "marche": et["marche"], "renforce": renforce})

    # -- R&D (budgets seulement en E1) --------------------------------------------------
    rd = []
    projets = set()
    for i, p in enumerate(brut.get("rd", []) or []):
        chemin = f"rd[{i}]"
        p = _cles(p, {"projet", "nom", "marche", "nouveau", "x", "intensite_visee", "budget", "faisabilite"}, chemin)
        if not isinstance(p.get("projet"), str) or p["projet"] in projets:
            raise ErreurDecision(f"{chemin}.projet", "identifiant de projet manquant ou en double")
        projets.add(p["projet"])
        entree = {k: v for k, v in sorted(p.items()) if k not in {"budget", "faisabilite", "nouveau"}}
        entree["budget"] = float(_nombre(p.get("budget", 0.0), f"{chemin}.budget"))
        entree["faisabilite"] = bool(p.get("faisabilite", False))
        entree["nouveau"] = bool(p.get("nouveau", False))
        rd.append(entree)

    estimations = list(brut.get("estimations_immediates", []) or [])
    if len(estimations) > registre.valeur("m06.max_estimations"):
        raise ErreurDecision("estimations_immediates", f"au plus {registre.valeur('m06.max_estimations')} par période")

    portefeuille = []
    for i, action in enumerate(brut.get("portefeuille", []) or []):
        chemin = f"portefeuille[{i}]"
        action = _cles(action, {"marque", "action", "projet", "nom", "marche"}, chemin)
        if action.get("action") != "maintenir":
            raise ErreurDecision(f"{chemin}.action", "seule l'action « maintenir » est disponible avant l'incrément E6")
        if action.get("marque") not in marques:
            raise ErreurDecision(f"{chemin}.marque", "marque inconnue pour cette entreprise")
        portefeuille.append({"marque": action["marque"], "action": "maintenir"})

    return {
        "entreprise": entreprise,
        "portefeuille": portefeuille,
        "rd": rd,
        "estimations_immediates": estimations,
        "mix": mix,
        "force_commerciale": force_commerciale,
        "capacite": capacite,
        "initiatives": initiatives,
        "etudes": etudes,
    }


def reconduction(precedent: Mapping[str, Any]) -> dict[str, Any]:
    """Jeu de décisions par défaut (`08` §4.1) : reconduction de la période précédente,
    sans nouveau lancement, projet, étude ni achat de parc ; les projets en cours gardent leur budget."""
    import copy

    d = copy.deepcopy(_degeler(precedent))
    d["portefeuille"] = []
    d["etudes"] = []
    d["estimations_immediates"] = []
    d["rd"] = [dict(p, faisabilite=False) for p in d.get("rd", []) if not p.get("nouveau")]
    if "capacite" in d:  # un achat de parc n'est jamais reconduit
        d["capacite"] = dict(d["capacite"], achat_parc_uc=0.0)
    return d


def _degeler(valeur: Any) -> Any:
    if isinstance(valeur, Mapping):
        return {k: _degeler(v) for k, v in valeur.items()}
    if isinstance(valeur, tuple):
        return [_degeler(v) for v in valeur]
    return valeur
