"""Vues dérivées de l'état (`08-modele-de-donnees.md` §3.4, M11 §3.3).

Les vues sont **construites à partir des étiquettes de visibilité**, jamais écrites à la main :
- `vue_publique(etat)` : champs `public` ;
- `vue_privee(etat, f)` : champs `prive` de l'entreprise f (clés et éléments qui lui appartiennent) ;
- un champ `console` n'apparaît dans aucune vue d'équipe.

Le résultat est une structure de dictionnaires, listes et scalaires, sérialisable en JSON.
L'ensemble d'information 𝓘_{f,t} (`VueEquipe`) réunit ces vues pour les périodes ≤ t, les études
livrées à f, ses rapports et sa décomposition causale en 4 barres (champs déclarés exacts).
C'est le seul objet que reçoivent le coach (M11) et les bots (M12).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from typing import Any

import numpy as np

from .etat.visibilite import CONSOLE, EXACT_DECLARE, PRIVE, PUBLIC

ABSENT = object()


def possessions(etat: Any, entreprise: str) -> frozenset[str]:
    """Identifiants qui appartiennent à l'entreprise : elle-même, ses marques (même retirées) et ses projets."""
    port = etat.sous_etats.get("portefeuille")
    ids = {entreprise}
    if port is not None:
        ids |= {m.id for m in port.marques if m.entreprise == entreprise}
        ids |= {p.id for p in port.projets if p.entreprise == entreprise}
    return frozenset(ids)


def _scalaire(v: Any) -> Any:
    if isinstance(v, np.generic):
        return v.item()
    return v


def _tout(valeur: Any) -> Any:
    """Copie d'une valeur dont la visibilité est établie ; les dataclasses imbriquées gardent leurs étiquettes."""
    if dataclasses.is_dataclass(valeur) and not isinstance(valeur, type):
        return _objet(valeur, INTERIEUR)
    if isinstance(valeur, Mapping):
        return {str(k): _tout(v) for k, v in valeur.items()}
    if isinstance(valeur, (list, tuple)):
        return [_tout(v) for v in valeur]
    if isinstance(valeur, np.ndarray):
        return ABSENT  # tableaux internes (fidélité des archétypes) : jamais exposés
    return _scalaire(valeur)


def _appartient(element: Any, entreprise: str) -> bool:
    if isinstance(element, Mapping):
        return element.get("entreprise") == entreprise
    return getattr(element, "entreprise", None) == entreprise


def _filtrer_prive(valeur: Any, entreprise: str, ids: frozenset[str]) -> Any:
    """Restreint un champ privé à ce qui appartient à l'entreprise (clés ou éléments)."""
    if isinstance(valeur, Mapping):
        return {str(k): _tout(v) for k, v in valeur.items() if k in ids}
    if isinstance(valeur, (list, tuple)):
        return [_tout(v) for v in valeur if _appartient(v, entreprise)]
    return ABSENT  # un scalaire privé sans propriétaire identifiable n'est pas exposé


PUBLIQUE, PRIVEE, INTERIEUR = "publique", "privee", "interieur"


def _objet(obj: Any, mode: str, entreprise: str = "", ids: frozenset[str] = frozenset()) -> dict[str, Any]:
    """Champs visibles d'une dataclass.

    - `publique` : champs `public` seulement ;
    - `privee` : champs `prive` et `exact_declare`, restreints à l'entreprise ;
    - `interieur` (élément déjà attribué) : `public`, `prive` et `exact_declare` en entier.
    Un champ `console` n'est jamais repris.
    """
    sortie: dict[str, Any] = {}
    for f in dataclasses.fields(obj):
        etiquette = f.metadata.get("visibilite")
        if etiquette not in (PUBLIC, PRIVE, EXACT_DECLARE, CONSOLE):
            raise ValueError(f"champ sans étiquette de visibilité : {type(obj).__name__}.{f.name}")
        valeur = getattr(obj, f.name)
        if etiquette == CONSOLE:
            continue
        if mode == INTERIEUR:
            v = _tout(valeur)
        elif etiquette == PUBLIC:
            if mode != PUBLIQUE:
                continue
            v = _tout(valeur)
        else:
            if mode != PRIVEE:
                continue
            v = _filtrer_prive(valeur, entreprise, ids)
        if v is not ABSENT:
            sortie[f.name] = v
    return sortie


def vue_publique(etat: Any) -> dict[str, Any]:
    """Champs publics de l'état d'une période."""
    sous_etats = {nom: _objet(se, PUBLIQUE) for nom, se in sorted(etat.sous_etats.items())}
    return {"periode": etat.periode, "sous_etats": {k: v for k, v in sous_etats.items() if v}}


def vue_privee(etat: Any, entreprise: str) -> dict[str, Any]:
    """Champs privés de l'entreprise pour une période (sans les champs publics, voir `vue_publique`)."""
    ids = possessions(etat, entreprise)
    sous_etats = {nom: _objet(se, PRIVEE, entreprise, ids) for nom, se in sorted(etat.sous_etats.items())}
    sortie: dict[str, Any] = {"periode": etat.periode, "sous_etats": {k: v for k, v in sous_etats.items() if v}}
    for nom in ("decisions_appliquees", "validations", "ecritures"):
        sortie[nom] = _filtrer_prive(getattr(etat, nom), entreprise, ids)
    return sortie


@dataclasses.dataclass(frozen=True)
class VueEquipe:
    """Ensemble d'information 𝓘_{f,t} (M11 §3.3). Toutes les listes sont indexées par période 0..t."""

    entreprise: str
    periode: int
    publique: tuple[Mapping[str, Any], ...]
    privee: tuple[Mapping[str, Any], ...]
    actualites: tuple[Mapping[str, Any], ...]
    rapports: tuple[Mapping[str, Any], ...]
    etudes: tuple[tuple[Mapping[str, Any], ...], ...]
    decompositions: tuple[Mapping[str, Any] | None, ...]
    journal: Mapping[int, Any]

    def etudes_de_type(self, type_etude: str, marche: str | None = None) -> list[Mapping[str, Any]]:
        """Études livrées d'un type (toutes périodes), de la plus ancienne à la plus récente."""
        return [e for par_periode in self.etudes for e in par_periode
                if e["type"] == type_etude and (marche is None or e["marche"] == marche) and not e.get("sans_objet")]


# ----------------------------------------------------------------------------------------
# Règles publiques du jeu (manuel du participant)
# ----------------------------------------------------------------------------------------
# Paramètres que le manuel publie : description du monde (marchés, attributs, segments, canaux, médias),
# limites des formulaires, barèmes de coûts, prix des études, générations de GPU annoncées et paramètres
# des bots. Les paramètres de comportement des clients (idéaux, importances, élasticités…) n'y figurent pas.
CLES_PUBLIQUES = (
    "partie.max_variation_prix",
    "partie.max_initiatives",
    "partie.max_marques_par_marche",
    "partie.max_dimensions_objectif_perceptuel",
    "m03.part_recherche_max",
    "m03.initiatives.couts",
    "m04.cout_etp",
    "m04.cout_recrutement",
    "m04.cout_licenciement",
    "m06.cout_faisabilite",
    "m06.max_projets_actifs",
    "m06.max_estimations",
    "m06.biais_estimation",
    "m07.depassement_plan",
    "m08.indice.poids",
    "m07.plafond_invest_min",
    "m07.plafond_invest_ratio",
    "m09.prix_etudes",
    "m09.echantillon_renforce",
    "m09.delta_experimentation",
    "m10.generations_gpu",
)
GROUPES_PUBLICS = ("m04.canaux", "m12")


@dataclasses.dataclass(frozen=True)
class ReglesPubliques:
    """Règles du jeu connues de toutes les équipes. Seule source de paramètres des bots (M12 §3.1)."""

    monde: Mapping[str, Any]
    valeurs: Mapping[str, Any]
    codes_marches: Mapping[str, str]  # marché -> lettre des identifiants (D, C)

    def valeur(self, cle: str) -> Any:
        if cle not in self.valeurs:
            raise KeyError(f"paramètre non publié dans le manuel : {cle}")
        return self.valeurs[cle]

    def groupe(self, prefixe: str) -> dict[str, Any]:
        """Éléments d'un groupe publié (par exemple `m12.archetypes` -> {defenseur: ..., ...})."""
        elements = {k[len(prefixe) + 1:]: v for k, v in self.valeurs.items()
                    if k.startswith(prefixe + ".") and "." not in k[len(prefixe) + 1:]}
        if not elements:
            raise KeyError(f"groupe non publié dans le manuel : {prefixe}")
        return elements


def regles_publiques(registre: Any) -> ReglesPubliques:
    """Extrait du registre de la partie (surcharges du scénario comprises) ce que publie le manuel."""
    from .scenario import CODE_MARCHE

    valeurs: dict[str, Any] = {k: registre.valeur(k, None) for k in CLES_PUBLIQUES}
    for prefixe in GROUPES_PUBLICS:
        for k in registre.cles():
            if k.startswith(prefixe + "."):
                valeurs[k] = registre.valeur(k, None)
    return ReglesPubliques(monde=registre.monde, valeurs=valeurs, codes_marches={m: c for c, m in CODE_MARCHE.items()})
