"""Sorties d'équipe et de console des études, rapports, décomposition et coach (M09, M11 ; incrément E8).

Pour chaque entreprise F et chaque période t, `equipes/F/periode-<tt>.json` contient ce que l'équipe
reçoit en fin de période, extrait de sa vue 𝓘_{F,t} : actualités du marché, rapport d'entreprise,
études livrées, décomposition causale en 4 barres, analyse des écarts, coach et journal.
`equipes/F/rapport.md` en donne une lecture. `console/decomposition.json` contient les valeurs exactes
de la décomposition (et, sur demande, le détail par levier), réservées à l'enseignant.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..engine.canonique import en_canonique
from ..engine.graines import Graines
from ..engine.modules import m11_rapports as m11
from ..engine.modules.m09_etudes import Historique


def historique(partie: Any) -> Historique:
    return Historique(partie.scenario, partie.registre, Graines(partie.graine), partie.etats, partie.console or {})


def calculer_decompositions(h: Historique, leviers: bool = False) -> dict[int, dict[str, Any]]:
    """Période -> entreprise -> décomposition exacte (et détail par levier si demandé)."""
    sortie: dict[int, dict[str, Any]] = {}
    for t in range(1, len(h.etats)):
        rejeux = m11.Rejeux(h, t)
        sortie[t] = {}
        for f in rejeux.entreprises:
            d = m11.decomposition(h, f, t, rejeux)
            if leviers:
                d["leviers"] = m11.detail_par_levier(h, f, t, rejeux)
            sortie[t][f] = d
    return sortie


def contenu_equipe(h: Historique, vue: Any, alpha: float, profil: str = "master") -> dict[str, Any]:
    """Ce que l'équipe reçoit en fin de période t, extrait de sa vue 𝓘_{F,t} (et de l'analyse des écarts de ses comptes)."""
    f, t = vue.entreprise, vue.periode
    return {
        "entreprise": f,
        "periode": t,
        "actualites": vue.actualites[t],
        "rapport": vue.rapports[t],
        "etudes": list(vue.etudes[t]),
        "decomposition": vue.decompositions[t],
        "ecarts": m11.analyse_des_ecarts(h, f, t) if t >= 1 else None,
        "coach": m11.coach(vue, h.registre, profil),
        "journal": m11.evaluer_journal(vue, t, alpha),
    }


def _json(objet: Any) -> str:
    return json.dumps(en_canonique(objet), ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def ecrire_sorties_equipes(dossier: Path, partie: Any, journal: Mapping[int, Mapping[str, Any]] | None = None,
                           leviers: bool = False, profil: str = "master") -> dict[str, list[dict[str, Any]]]:
    """Écrit les sorties d'équipe et de console ; renvoie, par entreprise, le résumé de chaque période."""
    h = historique(partie)
    journal = journal or {}
    decompositions = calculer_decompositions(h, leviers)
    (dossier / "console").mkdir(parents=True, exist_ok=True)
    (dossier / "console" / "decomposition.json").write_text(_json(decompositions), encoding="utf-8")
    alpha = float(partie.registre.valeur("m11.alpha_intervalle"))
    resumes: dict[str, list[dict[str, Any]]] = {}
    for f in sorted(e.id for e in partie.scenario.entreprises):
        rep = dossier / "equipes" / f
        rep.mkdir(parents=True, exist_ok=True)
        jf = {t: j[f] for t, j in journal.items() if f in j}
        vues = m11.vues_equipe(h, f, jf, {t: d[f] for t, d in decompositions.items()})
        resumes[f] = []
        for vue in vues:
            t = vue.periode
            contenu = contenu_equipe(h, vue, alpha, profil)
            (rep / f"periode-{t:02d}.json").write_text(_json(contenu), encoding="utf-8")
            resumes[f].append(contenu)
        (rep / "rapport.md").write_text(rapport_equipe(f, resumes[f]), encoding="utf-8")
    return resumes


def _e(x: float | None) -> str:
    if x is None:
        return "—"
    signe = "−" if x < 0 else ""
    return f"{signe}{round(abs(x)):,}".replace(",", " ") + " €"


def _n(x: float | None, decimales: int = 0) -> str:
    if x is None:
        return "—"
    signe = "−" if x < 0 else ("+" if decimales else "")
    return f"{signe}{abs(x):,.{decimales}f}".replace(",", " ").replace(".", ",")


LIBELLES = {"sieges": "ventes (sièges)", "part_valeur": "part en valeur (points)",
            "contribution_apres_marketing": "contribution après marketing", "contribution_nette": "contribution nette"}


def rapport_equipe(f: str, periodes: list[dict[str, Any]]) -> str:
    """Lecture Markdown des sorties d'une équipe."""
    lignes = [f"# Rapports de l'équipe {f}", ""]
    for p in periodes:
        t = p["periode"]
        lignes += [f"## Période {t}", ""]
        etudes = [(f"{e['type']} {e['nom']} ({e['marche']}{', renforcé' if e['renforce'] else ''})"
                   + (" — sans objet" if e.get("sans_objet") else "")) for e in p["etudes"]]
        lignes += ["Études livrées : " + ("; ".join(etudes) if etudes else "aucune") + ".", ""]
        d = p["decomposition"]
        if d:
            lignes += [("Décomposition causale (rejeu contrefactuel ; les interactions sont partagées par convention, "
                        "valeur de Shapley) :"), "",
                       "| Indicateur | Période précédente | Dynamique héritée | Vos décisions | Concurrents | Environnement | Cette période |",
                       "|---|---:|---:|---:|---:|---:|---:|"]
            for cle, v in d["indicateurs"].items():
                objet, nature = cle.split(":")
                dec = 1 if nature == "part_valeur" else 0
                fmt = (lambda x, dec=dec: _n(x, dec)) if nature in ("sieges", "part_valeur") else _e
                lignes.append(f"| {objet} — {LIBELLES[nature]} | {fmt(v['avant'])} | {fmt(v['herite'])} | {fmt(v['decisions'])} | "
                              f"{fmt(v['concurrents'])} | {fmt(v['environnement'])} | {fmt(v['apres'])} |")
            lignes.append("")
        ec = p["ecarts"]
        if ec:
            lignes += ["Analyse des écarts de contribution après marketing :", "",
                       "| Marque | Variation | Effets |", "|---|---:|---|"]
            for b, v in ec["par_marque"].items():
                effets = ", ".join(f"{k.replace('_', ' ')} {_e(x)}" for k, x in v["effets"].items())
                lignes.append(f"| {b} | {_e(v['variation'])} | {effets} |")
            lignes.append("")
        coach = p["coach"]
        if coach["actif"] and coach["affiches"]:
            lignes += ["Coach :", ""] + [f"- **{m['gravite']}** ({m['id']}) {m['texte']} *Voir : {m['lien']}.*" for m in coach["affiches"]]
            lignes.append("")
        j = p["journal"]
        if j:
            couverture = "—" if j["couverture"] is None else f"{j['couverture']:.0%}"
            lignes += [f"Journal : erreur moyenne {j['mape']:.0%}, biais {j['biais']:+.0%}, couverture des intervalles {couverture}.", ""]
    return "\n".join(lignes)
