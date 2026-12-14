"""Registre des paramètres (`docs/07-registre-parametres.yaml`).

Le registre est la source unique des valeurs numériques. Un scénario peut
surcharger les paramètres de classe S, E et T dans leurs bornes ; un paramètre
de classe L exige une justification écrite ; les classes D (dérivé) et C
(console) ne se surchargent pas dans un scénario.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

import yaml

from ..canonique import empreinte
from ..erreurs import ErreurRegistre, ValeurManquante

CLASSES = frozenset({"L", "S", "E", "D", "T", "C"})
STATUTS = frozenset({"fixe", "indicatif", "a_calibrer"})
SECTIONS_HORS_PARAMETRES = frozenset({"meta", "classes", "monde", "profils", "collisions_de_symboles"})
CLASSES_SURCHARGEABLES = frozenset({"S", "E", "T"})

_ABSENT = object()


@dataclasses.dataclass(frozen=True)
class Parametre:
    cle: str
    classe: str
    valeur: Any = None
    bornes: tuple[float, float] | None = None
    bornes_elements: Mapping[str, tuple[float, float]] = dataclasses.field(default_factory=dict)
    statut: str | None = None
    indexe: bool = False
    description: str | None = None


def chemin_registre_par_defaut() -> Path:
    """Cherche `docs/07-registre-parametres.yaml` en remontant depuis ce fichier."""
    for dossier in Path(__file__).resolve().parents:
        candidat = dossier / "docs" / "07-registre-parametres.yaml"
        if candidat.is_file():
            return candidat
    raise ErreurRegistre("registre introuvable : indiquez son chemin explicitement")


def _est_nombre(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _bornes(brut: Any, cle: str) -> tuple[float, float] | None:
    if brut is None:
        return None
    if not (isinstance(brut, list) and len(brut) == 2 and all(_est_nombre(b) for b in brut) and brut[0] <= brut[1]):
        raise ErreurRegistre(f"{cle} : bornes invalides {brut!r}")
    return (brut[0], brut[1])


def _verifier_bornes(valeur: Any, bornes: tuple[float, float] | None, cle: str) -> None:
    if bornes is None or valeur is None:
        return
    if _est_nombre(valeur):
        if not bornes[0] <= valeur <= bornes[1]:
            raise ErreurRegistre(f"{cle} : valeur {valeur} hors des bornes [{bornes[0]}, {bornes[1]}]")
    elif isinstance(valeur, Mapping):
        for k, v in valeur.items():
            _verifier_bornes(v, bornes, f"{cle}.{k}")
    elif isinstance(valeur, list):
        for i, v in enumerate(valeur):
            _verifier_bornes(v, bornes, f"{cle}[{i}]")


def _verifier_bornes_elements(valeur: Any, bornes_elements: Mapping[str, tuple[float, float]], cle: str) -> None:
    if not bornes_elements or not isinstance(valeur, Mapping):
        return
    for nom, bornes in bornes_elements.items():
        if nom in valeur:
            _verifier_bornes(valeur[nom], bornes, f"{cle}.{nom}")


def _construire(cle: str, noeud: Mapping[str, Any]) -> Parametre:
    classe = noeud.get("classe")
    if classe not in CLASSES:
        raise ErreurRegistre(f"{cle} : classe inconnue {classe!r}")
    statut = noeud.get("statut")
    if statut is not None and statut not in STATUTS:
        raise ErreurRegistre(f"{cle} : statut inconnu {statut!r}")
    bornes = _bornes(noeud.get("bornes"), cle)
    valeur = noeud.get("valeur")
    _verifier_bornes(valeur, bornes, cle)
    return Parametre(
        cle=cle,
        classe=classe,
        valeur=valeur,
        bornes=bornes,
        statut=statut,
        indexe=bool(noeud.get("indexe", False)),
        description=noeud.get("desc"),
    )


def _construire_element_de_groupe(cle: str, contenu: Any, meta: Mapping[str, Any]) -> Parametre:
    classe = meta.get("classe")
    if classe not in CLASSES:
        raise ErreurRegistre(f"{cle} : classe de groupe inconnue {classe!r}")
    bornes_elements = {
        nom[len("bornes_"):]: _bornes(b, f"{cle}.{nom}") for nom, b in meta.items() if nom.startswith("bornes_")
    }
    _verifier_bornes_elements(contenu, bornes_elements, cle)
    return Parametre(
        cle=cle,
        classe=classe,
        valeur=contenu,
        bornes_elements=MappingProxyType(bornes_elements),
        statut=meta.get("statut"),
        description=meta.get("desc"),
    )


def _est_parametre(noeud: Mapping[str, Any]) -> bool:
    return "classe" in noeud and ("valeur" in noeud or "voir" in noeud or noeud.get("classe") == "D")


def _parcourir(noeud: Mapping[str, Any], chemin: str, parametres: dict, alias: dict, cibles: dict) -> None:
    for cle, contenu in noeud.items():
        if not isinstance(contenu, Mapping):
            continue
        complet = f"{chemin}.{cle}" if chemin else str(cle)
        if cle == "cibles":
            cibles[chemin] = contenu
            continue
        if str(cle).endswith("_meta"):
            continue
        meta = noeud.get(f"{cle}_meta")
        if _est_parametre(contenu):
            if "voir" in contenu and "valeur" not in contenu:
                alias[complet] = contenu["voir"]
            else:
                parametres[complet] = _construire(complet, contenu)
        elif "voir" in contenu and "classe" not in contenu:
            alias[complet] = contenu["voir"]
        elif isinstance(meta, Mapping) and "classe" in meta:
            for sous, valeur in contenu.items():
                parametres[f"{complet}.{sous}"] = _construire_element_de_groupe(f"{complet}.{sous}", valeur, meta)
        else:
            _parcourir(contenu, complet, parametres, alias, cibles)


class Registre:
    """Registre immuable. `avec_surcharges` renvoie un nouveau registre."""

    def __init__(
        self,
        parametres: Mapping[str, Parametre],
        alias: Mapping[str, str],
        meta: Mapping[str, Any],
        monde: Mapping[str, Any],
        profils: Mapping[str, Any],
        cibles: Mapping[str, Any],
    ):
        self._parametres = MappingProxyType(dict(sorted(parametres.items())))
        self._alias = MappingProxyType(dict(alias))
        for source in self._alias:
            cible = self._resoudre(source)
            if cible not in self._parametres and not self.est_groupe(cible):
                raise ErreurRegistre(f"l'alias {source} renvoie vers {cible}, qui n'existe pas")
        self.meta = meta
        self.monde = monde
        self.profils = profils
        self.cibles = cibles
        self.empreinte = empreinte(
            {
                "meta": dict(meta),
                "parametres": {
                    k: {"classe": p.classe, "valeur": p.valeur, "bornes": p.bornes} for k, p in self._parametres.items()
                },
                "alias": dict(self._alias),
            }
        )

    @classmethod
    def charger(cls, chemin: str | Path | None = None) -> "Registre":
        chemin = Path(chemin) if chemin else chemin_registre_par_defaut()
        return cls.depuis_texte(chemin.read_text(encoding="utf-8"))

    @classmethod
    def depuis_texte(cls, texte: str) -> "Registre":
        """Registre à partir du texte YAML (utilisé aussi pour rejouer une partie depuis son manifeste)."""
        try:
            brut = yaml.safe_load(texte)
        except yaml.YAMLError as exc:
            raise ErreurRegistre(f"registre illisible : {exc}") from exc
        if not isinstance(brut, Mapping) or "meta" not in brut:
            raise ErreurRegistre("registre sans section meta")
        parametres: dict[str, Parametre] = {}
        alias: dict[str, str] = {}
        cibles: dict[str, Any] = {}
        for section, contenu in brut.items():
            if section in SECTIONS_HORS_PARAMETRES or not isinstance(contenu, Mapping):
                continue
            _parcourir(contenu, section, parametres, alias, cibles)
        return cls(parametres, alias, brut["meta"], brut.get("monde", {}), brut.get("profils", {}), cibles)

    # -- lecture ---------------------------------------------------------------
    @property
    def version(self) -> str:
        return str(self.meta.get("version"))

    def cles(self) -> list[str]:
        return list(self._parametres)

    def parametres(self) -> Mapping[str, Parametre]:
        return self._parametres

    def _resoudre(self, cle: str) -> str:
        vus = set()
        while cle in self._alias:
            if cle in vus:
                raise ErreurRegistre(f"alias circulaire : {cle}")
            vus.add(cle)
            cle = self._alias[cle]
        return cle

    def est_groupe(self, prefixe: str) -> bool:
        return any(k.startswith(prefixe + ".") for k in self._parametres)

    def groupe(self, prefixe: str) -> dict[str, Any]:
        """Valeurs des éléments d'un groupe (par exemple `m04.canaux` -> {direct: ..., app: ...})."""
        prefixe = self._resoudre(prefixe)
        elements = {k[len(prefixe) + 1:]: p.valeur for k, p in self._parametres.items() if k.startswith(prefixe + ".")}
        if not elements:
            raise ErreurRegistre(f"groupe inconnu : {prefixe}")
        return elements

    def parametre(self, cle: str) -> Parametre:
        cible = self._resoudre(cle)
        try:
            return self._parametres[cible]
        except KeyError:
            raise ErreurRegistre(f"paramètre inconnu : {cle}") from None

    def valeur(self, cle: str, defaut: Any = _ABSENT) -> Any:
        """Valeur du paramètre. Une valeur absente (null) est une erreur, sauf défaut explicite."""
        p = self.parametre(cle)
        if p.valeur is None:
            if defaut is not _ABSENT:
                return defaut
            raise ValeurManquante(f"le paramètre {cle} n'a pas de valeur : fixez-la dans les surcharges du scénario")
        return p.valeur

    # -- surcharges ------------------------------------------------------------
    def avec_surcharges(
        self, surcharges: Mapping[str, Any], justifications: Mapping[str, str] | None = None
    ) -> "Registre":
        justifications = justifications or {}
        nouveaux = dict(self._parametres)
        for cle in sorted(surcharges):
            valeur = surcharges[cle]
            if cle not in self._parametres:
                raise ErreurRegistre(f"surcharge d'un paramètre inconnu : {cle}")
            p = self._parametres[cle]
            if p.classe in {"D", "C"}:
                raise ErreurRegistre(f"{cle} : un paramètre de classe {p.classe} ne se surcharge pas dans un scénario")
            if p.classe == "L" and not str(justifications.get(cle, "")).strip():
                raise ErreurRegistre(f"{cle} : un paramètre de littérature (L) exige une justification écrite")
            _verifier_bornes(valeur, p.bornes, cle)
            _verifier_bornes_elements(valeur, p.bornes_elements, cle)
            nouveaux[cle] = dataclasses.replace(p, valeur=valeur)
        return Registre(nouveaux, self._alias, self.meta, self.monde, self.profils, self.cibles)
