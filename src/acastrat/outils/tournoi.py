"""Tournois de bots (M12 §6, incrément E9) : parties en parallèle, mesures agrégées.

Compositions :
- `rotation` : un archétype par entreprise, réattribués à chaque partie (permutations) pour neutraliser
  l'avantage des positions initiales du scénario ; tous au même niveau ;
- `niveaux` : un même archétype pour toutes les entreprises, niveaux Expert, Normal, Normal, Facile
  réattribués à chaque partie (hiérarchie des niveaux, M12 §8) ;
- `fixe` : les places données par `--places`, à l'identique dans chaque partie.

Mesures par partie (console) : indice final et rang, coupes automatiques, rejets et corrections de prix,
prix relatif et concentration sur le segment cible de chaque marque de bot (vraies ventes, console).
"""

from __future__ import annotations

import dataclasses
import itertools
import json
import os
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from ..engine import scenario as module_scenario
from ..engine.bots import ARCHETYPES, ConfigBot
from ..engine.registre import Registre
from ..engine.tournoi import Place, ResultatPartie, jouer_partie
from ..engine.vues import regles_publiques

ARCHETYPES_STRATEGIQUES = tuple(a for a in ARCHETYPES if a != "reactif")


def lire_place(texte: str) -> Place:
    """« defenseur:normal », « volume » (niveau normal), « reconduction », « aleatoire », « humain »."""
    texte = texte.strip()
    if texte in ("humain", ""):
        return None
    if texte in ("reconduction", "aleatoire") or texte.startswith("aleatoire:"):
        return texte
    archetype, _, niveau = texte.partition(":")
    return ConfigBot(archetype, niveau or "normal")


def lire_places(texte: str | None) -> dict[str, Place]:
    """« F1=defenseur:normal,F2=volume:expert » -> {F1: ConfigBot, …}."""
    places: dict[str, Place] = {}
    for morceau in (texte or "").split(","):
        if morceau.strip():
            f, _, valeur = morceau.partition("=")
            places[f.strip()] = lire_place(valeur)
    return places


def charger(registre_texte: str, scenario_texte: str) -> tuple[Any, Registre]:
    base = Registre.depuis_texte(registre_texte)
    scenario = module_scenario.depuis_dict(yaml.safe_load(scenario_texte), base)
    return scenario, scenario.registre(base)


def composition(mode: str, entreprises: Sequence[str], numero: int, graine: int, places: Mapping[str, Place],
                niveau: str, archetype: str) -> dict[str, Place]:
    """Places de la partie `numero` (graines de bot dérivées de la graine de la partie)."""
    n = len(entreprises)
    if mode == "fixe":
        return {f: dataclasses.replace(p, graine=graine * 100 + i) if isinstance(p, ConfigBot) else p
                for i, (f, p) in enumerate(sorted(places.items()))}
    if mode == "rotation":
        permutations = list(itertools.permutations(ARCHETYPES_STRATEGIQUES, n)) if n <= len(ARCHETYPES_STRATEGIQUES) else []
        ordre = np.random.default_rng(len(permutations)).permutation(len(permutations)) if permutations else []
        choix = permutations[int(ordre[numero % len(permutations)])] if permutations else \
            [ARCHETYPES_STRATEGIQUES[(numero + i) % len(ARCHETYPES_STRATEGIQUES)] for i in range(n)]
        return {f: ConfigBot(a, niveau, graine * 100 + i) for i, (f, a) in enumerate(zip(entreprises, choix, strict=True))}
    if mode == "niveaux":
        base = ["expert", "normal", "normal", "facile", "expert", "facile"][:n]
        decalage = numero % n
        niveaux = base[decalage:] + base[:decalage]
        return {f: ConfigBot(archetype, niv, graine * 100 + i) for i, (f, niv) in enumerate(zip(entreprises, niveaux, strict=True))}
    raise ValueError(f"composition inconnue : {mode}")


def mesures(resultat: ResultatPartie, scenario: Any) -> dict[str, Any]:
    """Résumé d'une partie (console) : classement, coupes, cohérence d'archétype."""
    etats = resultat.etats
    classement = resultat.classement()
    entreprises: dict[str, Any] = {}
    for f in scenario.ids_entreprises():
        place = resultat.places.get(f)
        coupes = sum(len(e.validations[f].coupes) for e in etats[1:] if f in e.validations)
        relatifs, concentrations = [], []
        for t, decisions in resultat.decisions_bots.items():
            d = decisions.get(f)
            if d is None or not d.diagnostic:
                continue
            etat = etats[t]
            marche = etat.sous_etat("marche")
            prix = {b: m["prix"] for x in etat.decisions_appliquees.values() for b, m in x.formulaires["mix"].items()}
            for b, cible in d.diagnostic.get("cibles", {}).items():
                if b not in prix:
                    continue
                s = cible["segment"]
                concurrents = {c: sum(v.get(s, {}).values()) for c, v in marche.ventes.items() if not c.startswith(f + "-")}
                tot = sum(concurrents.values())
                if tot > 0:
                    reference = sum(q * prix.get(c, 0.0) for c, q in concurrents.items()) / tot
                    relatifs.append(prix[b] / reference)
                ventes_b = {seg: sum(canaux.values()) for seg, canaux in marche.ventes.get(b, {}).items()}
                if sum(ventes_b.values()) > 0:
                    concentrations.append(ventes_b.get(s, 0.0) / sum(ventes_b.values()))
        entreprises[f] = {
            "place": place.libelle if isinstance(place, ConfigBot) else (place or "humain"),
            "archetype": place.archetype if isinstance(place, ConfigBot) else None,
            "niveau": place.niveau if isinstance(place, ConfigBot) else None,
            "indice": resultat.final[f]["indice"],
            "rang": classement.index(f) + 1,
            "coupes": coupes,
            "prix_relatif": sum(relatifs) / len(relatifs) if relatifs else None,
            "concentration": sum(concentrations) / len(concentrations) if concentrations else None,
        }
    return {"graine": resultat.graine, "entreprises": entreprises, "rejets": resultat.rejets,
            "corrections": len(resultat.corrections), "decisions": sum(len(d) for d in resultat.decisions_bots.values())}


def _jouer(args: tuple[str, str, int, int, Mapping[str, Place]]) -> dict[str, Any]:
    registre_texte, scenario_texte, graine, periodes, places = args
    scenario, registre = charger(registre_texte, scenario_texte)
    debut = time.perf_counter()
    resultat = jouer_partie(scenario, registre, graine, periodes, places)
    sortie = mesures(resultat, scenario)
    sortie["duree"] = time.perf_counter() - debut
    return sortie


def executer_tournoi(registre_texte: str, scenario_texte: str, parties: int, periodes: int, graine: int = 1,
                     mode: str = "rotation", places: Mapping[str, Place] | None = None, niveau: str = "normal",
                     archetype: str = "defenseur", processus: int | None = None) -> dict[str, Any]:
    if parties < 1 or periodes < 1:
        raise ValueError("il faut au moins une partie et une période")
    scenario, registre = charger(registre_texte, scenario_texte)
    regles = regles_publiques(registre)
    entreprises = scenario.ids_entreprises()
    inconnues = set(places or {}) - set(entreprises)
    if inconnues:
        raise ValueError(f"entreprise(s) inconnue(s) : {sorted(inconnues)}")
    taches = []
    for k in range(parties):
        g = graine + k
        compo = composition(mode, entreprises, k, g, places or {}, niveau, archetype)
        for place in compo.values():
            if isinstance(place, ConfigBot):
                place.verifier(regles)
        taches.append((registre_texte, scenario_texte, g, periodes, compo))
    debut = time.perf_counter()
    processus = processus or os.cpu_count() or 1
    if processus <= 1:
        resultats = [_jouer(x) for x in taches]
    else:
        with ProcessPoolExecutor(max_workers=processus) as pool:
            resultats = list(pool.map(_jouer, taches))
    duree = time.perf_counter() - debut
    return {"mode": mode, "parties": parties, "periodes": periodes, "graine": graine, "processus": processus,
            "duree": duree, "resultats": resultats, "synthese": synthese(resultats, mode, registre_texte)}


def synthese(resultats: Sequence[Mapping[str, Any]], mode: str, registre_texte: str) -> dict[str, Any]:
    """Victoires et rang moyen par place, coupes, rejets ; cohérence d'archétype ; hiérarchie des niveaux."""
    regles = Registre.depuis_texte(registre_texte)
    bandes = {a: v.get("prix_relatif") for a, v in regles.groupe("m12.archetypes").items()}
    par_place: dict[str, dict[str, Any]] = {}
    coherence: dict[str, list[bool]] = {}
    for r in resultats:
        for e in r["entreprises"].values():
            p = par_place.setdefault(e["place"], {"parties": 0, "victoires": 0, "rangs": [], "indices": [], "coupes": 0,
                                                  "prix_relatif": [], "concentration": []})
            p["parties"] += 1
            p["victoires"] += e["rang"] == 1
            p["rangs"].append(e["rang"])
            p["indices"].append(e["indice"])
            p["coupes"] += e["coupes"]
            if e["prix_relatif"] is not None:
                p["prix_relatif"].append(e["prix_relatif"])
            if e["concentration"] is not None:
                p["concentration"].append(e["concentration"])
            a = e["archetype"]
            if a and a != "reactif" and e["prix_relatif"] is not None and bandes.get(a):
                bas, haut = bandes[a]
                coherence.setdefault(a, []).append(bas - 0.10 <= e["prix_relatif"] <= haut + 0.10)
    places = {}
    for nom, p in sorted(par_place.items()):
        places[nom] = {
            "parties": p["parties"],
            "taux_victoire": p["victoires"] / p["parties"],
            "rang_moyen": sum(p["rangs"]) / len(p["rangs"]),
            "indice_moyen": sum(p["indices"]) / len(p["indices"]),
            "coupes": p["coupes"],
            "prix_relatif_moyen": sum(p["prix_relatif"]) / len(p["prix_relatif"]) if p["prix_relatif"] else None,
            "concentration_moyenne": sum(p["concentration"]) / len(p["concentration"]) if p["concentration"] else None,
        }
    hierarchie = {}
    if mode == "niveaux":
        for haut, bas in (("expert", "normal"), ("normal", "facile"), ("expert", "facile")):
            gagnes = total = 0
            for r in resultats:
                ent = list(r["entreprises"].values())
                for x in ent:
                    for y in ent:
                        if x["niveau"] == haut and y["niveau"] == bas:
                            total += 1
                            gagnes += x["indice"] > y["indice"]
            if total:
                hierarchie[f"{haut}>{bas}"] = gagnes / total
    return {
        "places": places,
        "rejets": sum(len(r["rejets"]) for r in resultats),
        "corrections": sum(r["corrections"] for r in resultats),
        "decisions": sum(r["decisions"] for r in resultats),
        "coherence_prix": {a: sum(v) / len(v) for a, v in sorted(coherence.items())},
        "hierarchie_niveaux": hierarchie,
        "duree_moyenne_partie": sum(r["duree"] for r in resultats) / len(resultats) if resultats else 0.0,
    }


def rapport_tournoi(t: Mapping[str, Any]) -> str:
    s = t["synthese"]
    lignes = [
        f"# Tournoi de bots — {t['parties']} parties de {t['periodes']} périodes (composition « {t['mode']} »)", "",
        f"Durée totale : {t['duree']:.1f} s sur {t['processus']} processus ; {s['duree_moyenne_partie']:.2f} s par partie.",
        f"Jeux de décisions de bots : {s['decisions']} ; rejetés : {s['rejets']} ; prix relevés au prix minimal affiché : {s['corrections']}.",
        "",
        "| Place | Parties | Victoires | Rang moyen | Indice moyen | Coupes | Prix relatif | Concentration |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for nom, p in s["places"].items():
        pr = f"{p['prix_relatif_moyen']:.2f}" if p["prix_relatif_moyen"] is not None else "—"
        co = f"{p['concentration_moyenne']:.0%}" if p["concentration_moyenne"] is not None else "—"
        lignes.append(f"| {nom} | {p['parties']} | {p['taux_victoire']:.0%} | {p['rang_moyen']:.2f} | {p['indice_moyen']:.0f} | "
                      f"{p['coupes']} | {pr} | {co} |")
    if s["coherence_prix"]:
        lignes += ["", "Cohérence de prix (prix relatif moyen dans la bande de l'archétype ± 0,10) : "
                   + ", ".join(f"{a} {v:.0%}" for a, v in s["coherence_prix"].items()) + "."]
    if s["hierarchie_niveaux"]:
        lignes += ["", "Hiérarchie des niveaux (part des comparaisons gagnées, même archétype) : "
                   + ", ".join(f"{k} {v:.0%}" for k, v in s["hierarchie_niveaux"].items()) + "."]
    return "\n".join(lignes) + "\n"


def ecrire_tournoi(dossier: Path, t: Mapping[str, Any]) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "tournoi.json").write_text(json.dumps(t, ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    (dossier / "tournoi.md").write_text(rapport_tournoi(t), encoding="utf-8")
