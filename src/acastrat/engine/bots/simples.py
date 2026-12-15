"""M12 §4.8 — Bots de test : reconduction et aléatoire borné (robustesse du moteur)."""

from __future__ import annotations

import copy
from typing import Any

from ..vues import ReglesPubliques, VueEquipe
from .bot import ConfigBot, DecisionBot, _normaliser, _Session


def reconduction(vue: VueEquipe) -> DecisionBot:
    """Ne soumet rien : le moteur applique le jeu par défaut (reconduction, `08` §4.1)."""
    return DecisionBot(vue.entreprise, vue.periode + 1, {}, {"previsions": []}, ("[M12/RECONDUCTION] jeu par défaut.",), {})


def aleatoire(vue: VueEquipe, regles: ReglesPubliques, graine: int = 0) -> DecisionBot:
    """Décisions valides tirées au hasard autour des décisions précédentes (bornes du formulaire respectées,
    budget non contrôlé : les coupes automatiques s'appliquent)."""
    s = _Session(vue, regles, ConfigBot("defenseur", "facile", graine))
    rng = s.rng
    precedentes = copy.deepcopy(s.precedentes)
    marques = s.marques()
    budget = s.budget()
    monde = regles.monde
    variation = float(regles.valeur("partie.max_variation_prix"))
    mix, force = {}, {}
    for b, marche in sorted(marques.items()):
        prec = precedentes["mix"][b]
        prix = float(prec["prix"]) * float(rng.uniform(1 - variation * 0.95, 1 + variation * 0.95))
        plancher = s.plancher(b)
        if plancher is not None:
            prix = max(prix, plancher)
        segments = list(monde["marches"][marche]["segments"])
        categories = list(monde["categories_media"])
        mix[b] = {
            "prix": round(prix, 2),
            "plan_capacite": int(max(0.0, s.demande(b) * float(rng.uniform(0.6, 1.5)))),
            "pub": {
                "budget": round(float(rng.uniform(0.0, 0.5)) * budget / max(1, len(marques)), 2),
                "part_recherche": round(float(rng.uniform(0.0, float(regles.valeur("m03.part_recherche_max")))), 4),
                "segments": _normaliser({x: float(rng.random()) + 1e-3 for x in segments}),
                "medias": _normaliser({c: float(rng.random()) + 1e-3 for c in categories}),
            },
            "objectifs_perceptuels": [],
        }
        fc = precedentes.get("force_commerciale", {}).get(b, {})
        force[b] = {
            "etp_grands_comptes": round(fc.get("etp_grands_comptes", 0) * float(rng.uniform(0.7, 1.3))),
            "etp_integrateurs": round(fc.get("etp_integrateurs", 0) * float(rng.uniform(0.7, 1.3))),
            "budget_app": round(float(rng.uniform(0.0, 1.0e6)), 2),
            "budget_direct": round(float(rng.uniform(0.0, 1.0e6)), 2),
        }
    types = [f"E{i}" for i in range(1, 15)]
    marches = sorted(set(marques.values()))
    etudes: list[dict[str, Any]] = []
    for i in rng.choice(len(types), size=3, replace=False):
        etudes.append({"type": types[int(i)], "marche": marches[0], "renforce": False})
    decisions = {
        "portefeuille": [],
        "rd": [],
        "estimations_immediates": [],
        "mix": mix,
        "force_commerciale": force,
        "capacite": {"achat_parc_uc": 0.0, "priorite": []},
        "initiatives": [],
        "etudes": etudes,
    }
    return DecisionBot(vue.entreprise, vue.periode + 1, decisions, {"previsions": []}, ("[M12/ALEATOIRE] décisions tirées au hasard.",), {})
