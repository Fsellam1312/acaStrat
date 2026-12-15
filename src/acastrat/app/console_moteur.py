"""Outils de la console de l'enseignant, exécutés dans le processus de calcul (`moteur.w_*`).

- catalogue des actions (événements M10 §4.6, prêts M08 §4.5) avec leurs bornes, pour construire les formulaires ;
- contrôle des actions saisies, par les fonctions mêmes du moteur (rien n'est revalidé à part) ;
- variables internes d'une période (ce que les équipes ne voient pas : population, idéaux, perceptions, comptes) ;
- classeur Excel complet de la partie.

Tous les montants sortent en euros.
"""

from __future__ import annotations

import re
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..engine.canonique import en_canonique
from ..engine.erreurs import ErreurDecision
from ..engine.modules import m10_environnement as m10
from ..engine.modules.communs import segments_du_marche
from ..engine.modules.m08_finance import capital_restant, indice_final, prets_accordes
from ..engine.registre import Registre
from ..outils.excel import ecrire_classeur


def _bornes(registre: Registre, cle: str, defaut: tuple[float, float]) -> list[float]:
    b = registre.parametre(cle).bornes
    return [float(x) for x in (b or defaut)]


def catalogue(registre: Registre, entreprises: Sequence[str]) -> dict[str, Any]:
    """Description des actions de console : un formulaire par type, avec bornes et valeurs par défaut."""
    ev = registre.groupe("m10.evenements")
    reg = registre.groupe("m10.reglementation")
    marches = sorted(registre.monde["marches"])
    segments = {m: list(segments_du_marche(registre, m)) for m in marches}
    regulables = {m: [k for k, v in registre.monde["marches"][m]["attributs"].items() if v.get("regulable")] for m in marches}
    plages = {m: {k: list(v["plage"]) for k, v in registre.monde["marches"][m]["attributs"].items()} for m in marches}
    securite = {m: regulables[m] + [k for k in ("prudence",) if k in registre.monde["marches"][m]["attributs"]] for m in marches}
    gpu = _bornes(registre, "m10.saut_generation_gpu", (0.0, 0.5))
    macro = _bornes(registre, "m10.croissance_pib", (-0.05, 0.06))
    evenements = [
        {"code": m10.REG, "preavis_min": int(reg["preavis_min"]), "preavis_defaut": int(reg["preavis_defaut"]),
         "description": "Seuil minimal d'un attribut réglementable, sur un périmètre de segments ; les marques non conformes "
                        "sont exclues du périmètre ou paient une amende.",
         "champs": [
             {"cle": "marche", "type": "choix", "options": marches, "defaut": marches[0]},
             {"cle": "attribut", "type": "choix_marche", "options": regulables},
             {"cle": "seuil", "type": "nombre", "plage_attribut": plages},
             {"cle": "segments", "type": "segments", "options": segments, "defaut": reg["perimetre_defaut"]},
             {"cle": "sanction", "type": "choix", "options": ["exclusion", "amende"], "defaut": reg["sanction_defaut"]},
             {"cle": "taux", "type": "nombre", "min": 0.05, "max": 0.30, "defaut": registre.valeur("m10.reglementation.taux_amende", 0.1),
              "si": {"sanction": "amende"}},
         ]},
        {"code": m10.GPU, "preavis_min": 1, "preavis_defaut": 1,
         "description": "Nouvelle génération de GPU : le coût du calcul baisse d'un coup ; le parc acheté avant perd de sa valeur.",
         "champs": [{"cle": "saut", "type": "nombre", "min": gpu[0], "max": gpu[1],
                     "defaut": registre.valeur("m10.saut_generation_gpu", gpu[0])}]},
        {"code": m10.FREE, "preavis_min": 1, "preavis_defaut": 1,
         "description": "Les alternatives gratuites progressent : une part des clients des segments visés renonce à payer.",
         "champs": [{"cle": "saut", "type": "nombre", "min": 0.0, "max": float(ev["saut_gratuit_max"]), "defaut": 0.05},
                    {"cle": "segments", "type": "segments", "options": segments, "defaut": {m: segments[m] for m in marches}}]},
        {"code": m10.MACRO, "preavis_min": 1, "preavis_defaut": 1,
         "description": "Prévision de croissance du PIB pour les périodes à venir (remplace la trajectoire du scénario).",
         "champs": [{"cle": "croissances", "type": "liste_nombres", "min": macro[0], "max": macro[1],
                     "longueur_max": int(ev["macro_periodes_max"]), "defaut": [0.0]}]},
        {"code": m10.INCIDENT, "preavis_min": 0, "preavis_defaut": 0,
         "description": "Incident de sécurité dans le secteur : les attentes de sécurité et leur importance montent.",
         "champs": [{"cle": "marche", "type": "choix", "options": marches, "defaut": marches[0]},
                    {"cle": "attributs", "type": "multi_marche", "options": securite},
                    {"cle": "saut_ideal", "type": "nombre", "min": 0.0, "max": float(ev["incident_ideal_max"]),
                     "defaut": float(ev["incident_ideal_max"])},
                    {"cle": "hausse_importance", "type": "nombre", "min": 0.0, "max": float(ev["incident_importance_max"]),
                     "defaut": float(ev["incident_importance_max"])},
                    {"cle": "segments", "type": "segments", "options": segments}]},
        {"code": m10.COST, "preavis_min": 0, "preavis_defaut": 0,
         "description": f"Variation d'une catégorie de coûts. Au-delà de ±{float(ev['cout_sans_preavis_max']):.0%}, "
                        "un préavis d'une période est exigé.",
         "champs": [{"cle": "categorie", "type": "choix", "options": list(m10.CATEGORIES_COUTS), "defaut": "medias"},
                    {"cle": "variation", "type": "nombre", "min": -float(ev["variation_cout_max"]),
                     "max": float(ev["variation_cout_max"]), "defaut": 0.05}]},
        {"code": m10.PRIX, "preavis_min": 1, "preavis_defaut": 1,
         "description": "Contrôle des prix : la hausse de prix d'une période à l'autre est plafonnée.",
         "champs": [{"cle": "hausse_max", "type": "nombre", "min": 0.0, "max": float(registre.valeur("partie.max_variation_prix")),
                     "defaut": 0.05},
                    {"cle": "duree", "type": "entier", "min": 1, "max": int(ev["controle_prix_duree_max"]), "defaut": 1},
                    {"cle": "marches", "type": "multi", "options": marches, "defaut": marches}]},
        {"code": m10.CODEQ, "preavis_min": 0, "preavis_defaut": 0,
         "description": "Accélérateur d'adoption de Codeq : l'éveil spontané de la catégorie augmente.",
         "champs": [{"cle": "hausse", "type": "nombre", "min": 0.0, "max": float(ev["acceleration_codeq_max"]), "defaut": 0.5}]},
    ]
    for e in evenements:
        e["libelle"] = m10.LIBELLES[e["code"]]
    return en_canonique({
        "evenements": evenements,
        "pret": {"entreprises": list(entreprises), "taux_defaut": 0.08, "duree_defaut": 3},
        "segments": segments,
    })


def controler_actions(registre: Registre, entreprises: Sequence[str], periode: int, actions: Sequence[Any]) -> list[dict[str, Any]]:
    """Chaque action, telle que le moteur la lira à la clôture : normalisée, ou refusée avec le message du moteur."""
    sortie = []
    for rang, a in enumerate(actions):
        ligne: dict[str, Any] = {"rang": rang, "action": a, "ok": True, "erreur": None, "resultat": None}
        try:
            if not isinstance(a, Mapping):
                raise ErreurDecision("action", "objet attendu")
            if a.get("type") == "evenement":
                ligne["resultat"] = m10.normaliser_evenement(registre, a, periode, f"EV{periode}-C{rang}", "action")
            elif a.get("type") == "pret":
                p = prets_accordes([a], periode, entreprises)[0]
                ligne["resultat"] = {"entreprise": p["entreprise"], "montant": p["principal"] / 100, "taux": p["taux"], "duree": p["duree"],
                                     "echeancier": [{k: (v / 100 if k != "periode" else v) for k, v in e.items()} for e in p["echeancier"]]}
            else:
                raise ErreurDecision("action.type", "type d'action inconnu (evenement ou pret)")
        except ErreurDecision as exc:
            champ = re.sub(r"^(action|console\[\d+\])\.?", "", exc.chemin)
            ligne.update(ok=False, erreur=f"{champ} : {exc.message}" if champ else exc.message)
        sortie.append(en_canonique(ligne))
    return sortie


def _e(centimes: Any) -> float:
    return round(float(centimes) / 100, 2)


def variables_internes(etats: Sequence[Any], scenario: Any, registre: Registre, t: int) -> dict[str, Any]:
    """Vue de l'enseignant sur la période t : marché réel, marques et entreprises (montants en euros)."""
    e = etats[t]
    env, dem, marche = e.sous_etat("env"), e.sous_etat("demande"), e.sous_etat("marche")
    fin, port = e.sous_etat("finance"), e.sous_etat("portefeuille")
    perc, com = e.sous_etat("perceptions"), e.sous_etat("communication")
    noms = {x.id: x.nom for x in scenario.entreprises}
    segments = []
    for m in sorted(registre.monde["marches"]):
        for s in segments_du_marche(registre, m):
            ventes = {b: sum(c.values()) for b, segs in marche.ventes.items() for seg, c in segs.items() if seg == s}
            total = sum(ventes.values())
            segments.append({
                "segment": s, "marche": m, "population": dem.population.get(s, 0.0), "potentiel": dem.potentiel.get(s, 0.0),
                "ventes": total, "penetration": total / dem.population[s] if dem.population.get(s) else 0.0,
                "prix_ideal": env.prix_ideal.get(s), "prix_paye": marche.prix_payes.get(s),
                "ideal": dict(env.ideaux.get(s, {})), "importances": dict(env.importances.get(s, {})),
                "parts": {b: q / total for b, q in sorted(ventes.items()) if total > 0 and q > 0},
            })
    marques = []
    prix = {b: m["prix"] for x in e.decisions_appliquees.values() for b, m in x.formulaires["mix"].items()}
    for b in port.marques:
        if b.statut != "active" and b.id not in marche.ventes:
            continue
        ventes = {s: sum(c.values()) for s, c in marche.ventes.get(b.id, {}).items()}
        c = fin.comptes[b.entreprise].par_marque.get(b.id, {}) if b.entreprise in fin.comptes else {}
        marques.append({
            "marque": b.id, "nom": b.nom, "entreprise": b.entreprise, "marche": b.marche, "statut": b.statut,
            "prix": prix.get(b.id), "attributs": dict(b.attributs), "perceptions": dict(perc.perceptions.get(b.id, {})),
            "notoriete": dict(com.notoriete.get(b.id, {})), "ventes": sum(ventes.values()), "ventes_segments": ventes,
            "chiffre_affaires": _e(c.get("chiffre_affaires", 0)), "contribution": _e(c.get("contribution_apres_marketing", 0)),
        })
    entreprises = []
    for f in scenario.ids_entreprises():
        c = fin.comptes[f].division
        prets = [p for p in fin.prets if p["entreprise"] == f]
        entreprises.append({
            "entreprise": f, "nom": noms.get(f, f), "chiffre_affaires": _e(c["chiffre_affaires"]),
            "contribution_nette": _e(c["contribution_nette"]), "budget": _e(fin.budget_courant[f]),
            "budget_suivant": _e(fin.budget_suivant[f]), "indice": fin.indice.get(f),
            "composantes": dict(fin.composantes_indice.get(f, {})),
            "dette": _e(sum(capital_restant(p, t) for p in prets)),
            "coupes": len(e.validations[f].coupes) if f in e.validations else 0,
        })
    sortie = {"periode": t, "alternatives_gratuites": env.alternatives_gratuites, "croissance_pib": env.croissance_pib,
              "evenements": [dict(x) for x in env.evenements], "segments": segments, "marques": marques, "entreprises": entreprises}
    if t == len(etats) - 1 and t >= 1:
        sortie["indice_final"] = indice_final(registre, scenario, etats)
    return en_canonique(sortie)


def classeur_partie(etats: Sequence[Any], scenario: Any, registre: Registre) -> bytes:
    """Classeur Excel de l'enseignant : indice, comptes, marques, prêts, contrôles, grand livre (toutes périodes simulées)."""
    final = indice_final(registre, scenario, etats) if len(etats) > 1 else {}
    with tempfile.TemporaryDirectory() as d:
        chemin = Path(d) / "partie.xlsx"
        ecrire_classeur(chemin, etats, final)
        return chemin.read_bytes()
