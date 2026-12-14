"""Table des modules du pipeline (`05-graphe-causal.md` §2 et §7).

Chaque déclaration donne l'étape, les sous-états écrits et les sous-états de la
période courante lus. `verifier_declarations` contrôle à l'import :
- étapes 0 à 14, uniques ;
- un sous-état n'est écrit que par son module propriétaire (`PROPRIETAIRES`) ;
  les deux moitiés d'un même module (M06a/M06b, M07a/M07b) peuvent l'écrire,
  la seconde à condition de lire la première ;
- un module ne lit en période t qu'un sous-état produit à une étape antérieure (acyclicité).
Les modules pas encore implémentés sont des déclarations fidèles avec un corps `sans_effet` (`implemente=False`).
"""

from __future__ import annotations

from ..erreurs import ErreurPipeline
from ..etat import PROPRIETAIRES
from . import (
    m01_choix,
    m02_perceptions,
    m03_communication,
    m04_distribution,
    m05_demande,
    m06_rd,
    m07_capacite,
    m08_finance,
    m10_environnement,
)
from .contexte import Contexte, Declaration, Sortie, sans_effet

TOUT = ("env", "demande", "portefeuille", "perceptions", "communication", "distribution", "capacite", "marche", "finance")

DECLARATIONS: tuple[Declaration, ...] = (
    Declaration("M08a", 0, "Contrôle des décisions et coupes budgétaires", (), (), m08_finance.controler),
    Declaration("M10", 1, "Environnement", ("env",), (), m10_environnement.executer),
    Declaration("M05", 2, "Demande de catégorie", ("demande",), ("env",), m05_demande.executer),
    Declaration("M06a", 3, "Portefeuille et projets R&D", ("portefeuille",), ("env",), m06_rd.executer_portefeuille),
    Declaration("M02", 4, "Perceptions", ("perceptions",), ("env", "demande", "portefeuille"), m02_perceptions.executer),
    Declaration("M03", 5, "Communication", ("communication",), ("env", "demande", "portefeuille"), m03_communication.executer),
    Declaration("M04", 6, "Distribution", ("distribution",), ("env", "demande", "portefeuille", "communication"), m04_distribution.executer),
    Declaration("M07a", 7, "Capacité", ("capacite",), ("env", "portefeuille"), m07_capacite.executer_allocation),
    Declaration(
        "M01", 8, "Choix et ventes", ("marche",),
        ("env", "demande", "portefeuille", "perceptions", "communication", "distribution", "capacite"),
        m01_choix.executer,
    ),
    Declaration("M07b", 9, "Coûts du calcul", ("capacite",), ("env", "portefeuille", "capacite", "marche"), m07_capacite.executer_reglement),
    Declaration("M06b", 10, "Achèvement R&D", ("portefeuille",), ("env", "portefeuille"), m06_rd.executer_achevement),
    Declaration(
        "M08b", 11, "Comptabilité et budget", ("finance",),
        ("env", "portefeuille", "distribution", "capacite", "marche"),
        m08_finance.comptabiliser,
    ),
    # M09 et M11 lisent l'historique et n'écrivent rien : études et rapports sont calculés à la demande,
    # hors du pipeline (m09_etudes, m11_rapports), car ils rejouent des périodes (expérimentations, décomposition).
    Declaration("M09", 12, "Études de marché", (), TOUT, sans_effet),
    Declaration("M11", 13, "Rapports", (), TOUT, sans_effet),
    Declaration("M12", 14, "Bots", ("bots",), (), sans_effet, implemente=False),
)


def verifier_declarations(declarations: tuple[Declaration, ...] = DECLARATIONS) -> None:
    etapes = [d.etape for d in declarations]
    if etapes != list(range(len(declarations))):
        raise ErreurPipeline(f"étapes non consécutives depuis 0 : {etapes}")
    produits: dict[str, Declaration] = {}
    for d in declarations:
        for nom in d.lit:
            if nom not in PROPRIETAIRES:
                raise ErreurPipeline(f"{d.code} lit un sous-état inconnu : {nom}")
            if nom not in produits:
                raise ErreurPipeline(f"{d.code} (étape {d.etape}) lit « {nom} », produit à une étape ultérieure ou jamais")
        for nom in d.ecrit:
            proprietaire = PROPRIETAIRES.get(nom)
            if proprietaire is None:
                raise ErreurPipeline(f"{d.code} écrit un sous-état inconnu : {nom}")
            if proprietaire != d.famille:
                raise ErreurPipeline(f"{d.code} écrit « {nom} », dont le propriétaire est {proprietaire}")
            if nom in produits and nom not in d.lit:
                raise ErreurPipeline(f"{d.code} réécrit « {nom} » sans le lire")
            produits[nom] = d


verifier_declarations()

__all__ = ["DECLARATIONS", "Contexte", "Declaration", "Sortie", "sans_effet", "verifier_declarations"]
