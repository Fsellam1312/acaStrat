"""Classeur Excel de décisions d'une équipe (jalon PP1, partie papier ; journal D29).

`ecrire_classeur_decisions` produit, pour l'équipe F et la période t, un classeur prérempli avec le jeu par
défaut (reconduction de t−1, comme le moteur l'appliquerait sans soumission). `lire_classeur_decisions` le relit
en un jeu de décisions au format du schéma (`engine/decisions/schema.py`) et garde, pour chaque champ, la cellule
d'origine : une erreur du contrôle de l'étape 0 est rapportée à sa feuille et à sa cellule.

Le classeur est un formulaire : les colonnes grisées sont des informations, seules les colonnes blanches sont lues.
Le classeur porte l'empreinte de l'état t−1 (feuille masquée `_acastrat`) : un classeur d'une autre partie, d'une
autre équipe ou d'une autre période est refusé.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from ..engine.decisions import reconduction
from ..engine.decisions.schema import ETUDES, ETUDES_RENFORCABLES
from ..engine.erreurs import ErreurDecision, ErreurMoteur
from ..engine.etat import EtatPeriode
from ..engine.modules import m06_rd as m06
from ..engine.modules.m08_finance import prix_plancher
from ..engine.modules.m09_etudes import NOMS as NOMS_ETUDES
from ..engine.registre import Registre
from .rapport_excel import mise_en_page

FORMAT_CLASSEUR = 1
EUROS = '#,##0 "€"'
PRIX = '#,##0.00 "€"'
ENTIER = "#,##0"
POURCENT = "0.0 %"
ENTETE = Font(bold=True, color="FFFFFF")
FOND_ENTETE = PatternFill("solid", fgColor="2F4F6F")
FOND_INFO = PatternFill("solid", fgColor="E7E6E6")
FOND_SAISIE = PatternFill("solid", fgColor="FFFFFF")
TITRE = Font(bold=True, size=14)
LIGNE_ENTETE = 3  # les tableaux commencent ligne 3 (titre en 1, consigne en 2)
NOUVEAUX_PROJETS = 4  # lignes vides par marché
LIGNES_PORTEFEUILLE = 6
LIGNES_JOURNAL = 8
INDICATEURS_JOURNAL = ("ventes", "part_valeur", "part_volume", "contribution_nette")
OUI = ("oui", "o", "x", "vrai", "true", "1", "yes")
NON = ("non", "n", "", "faux", "false", "0", "no")
DIMENSIONS_OBJECTIFS = 2
NOUVELLE = "(si vous la lancez)"
TOLERANCE_SAISIE = 0.005  # répartition saisie : 99,5 % à 100,5 %, ramenée à 100 % (arrondis de saisie)

F_MIX, F_CIBLES, F_MEDIAS, F_OBJECTIFS = "Mix", "Cibles pub", "Médias", "Objectifs perceptuels"
F_FC, F_CAPACITE, F_RD, F_PORTEFEUILLE = "Force commerciale", "Capacité", "R&D en cours", "Portefeuille"
F_ETUDES, F_INITIATIVES, F_JOURNAL, F_META = "Études", "Initiatives", "Journal", "_acastrat"


class ErreurClasseur(ErreurMoteur):
    """Classeur illisible ou décisions refusées : `messages` liste chaque problème avec sa feuille et sa cellule."""

    def __init__(self, messages: Sequence[str]):
        self.messages = list(messages)
        super().__init__("\n".join(self.messages))


def libelle(code: str) -> str:
    return code.replace("_", " ").capitalize()


def nom_feuille_projets(marche: str) -> str:
    return f"Nouveaux projets {marche.capitalize()}"


# ----------------------------------------------------------------------------------------
# Ce que le formulaire affiche
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass(frozen=True)
class Formulaire:
    entreprise: str
    nom_entreprise: str
    periode: int  # période décidée
    empreinte: str  # empreinte de l'état t−1
    marques: dict[str, tuple[str, str]]  # actives : id -> (marché, nom)
    prochaines_marques: dict[str, str]  # marché -> identifiant de la prochaine marque
    prochains_projets: dict[str, list[str]]  # marché -> identifiants libres
    defaut: dict[str, Any]  # jeu par défaut (reconduction)
    projets_en_cours: list[Any]
    projets_acheves: list[Any]
    budget: float  # euros (hors prêts de la période)
    prix_precedent: dict[str, float]
    prix_minimal: dict[str, float | None]
    variation_max: float
    effectifs: dict[str, dict[str, int]]
    ipc: float
    prix_etudes: dict[tuple[str, str], float]  # (type, marché) -> € indexés
    facteur_renforce: float
    couts_initiatives: dict[str, str]


def formulaire(precedent: EtatPeriode, entreprise: str, registre: Registre, scenario: Any) -> Formulaire:
    """Données du formulaire de l'équipe pour la période `precedent.periode + 1` (lues dans sa vue : portefeuille,
    rapports et règles publiques ; le prix minimal est celui qu'affiche le bouton « Vérifier »)."""
    portefeuille = precedent.sous_etat("portefeuille")
    env = precedent.sous_etat("env")
    finance = precedent.sous_etat("finance")
    distribution = precedent.sous_etat("distribution")
    marches = list(registre.monde["marches"])
    actives = {m.id: (m.marche, m.nom) for m in portefeuille.actives(entreprise)}
    numeros = {k: 0 for k in marches}
    for m in portefeuille.marques:
        if m.entreprise == entreprise:
            numeros[m.marche] = max(numeros[m.marche], int(m.id.rsplit("-", 1)[1]))
    num_projets = {k: 0 for k in marches}
    for p in portefeuille.projets:
        if p.entreprise == entreprise:
            num_projets[p.marche] = max(num_projets[p.marche], int(p.id.rsplit("-", 1)[1]))
    en_cours = {p.id for p in portefeuille.projets if p.statut == m06.EN_COURS}
    appliquees = precedent.decisions_appliquees.get(entreprise)
    defaut = reconduction(appliquees.formulaires, en_cours, registre.valeur("m03.part_recherche_max")) if appliquees else {}
    ipc = float(env.ipc_suivant)
    try:
        prix = registre.valeur("m09.prix_etudes") or {}
    except Exception:  # noqa: BLE001 — registre sans prix d'études : la feuille reste sans prix
        prix = {}
    prix_etudes = {}
    for e in ETUDES:
        for k in marches:
            p = prix.get(e)
            if p is not None:
                prix_etudes[(e, k)] = float(p[k] if isinstance(p, Mapping) else p) * ipc
    couts = {}
    for code, c in (registre.valeur("m03.initiatives.couts") or {}).items():
        couts[code] = (f"{c['par_siege'] * ipc:,.2f} € par siège planifié" if "par_siege" in c
                       else f"{c['fixe'] * ipc:,.0f} €").replace(",", " ")
    prix_prec = {b: float(defaut["mix"][b]["prix"]) for b in actives if b in defaut.get("mix", {})}
    return Formulaire(
        entreprise=entreprise,
        nom_entreprise=next((getattr(e, "nom", entreprise) for e in scenario.entreprises if e.id == entreprise), entreprise),
        periode=precedent.periode + 1,
        empreinte=precedent.empreinte(),
        marques=actives,
        prochaines_marques={k: m06.id_marque(entreprise, k, numeros[k] + 1) for k in marches},
        prochains_projets={k: [m06.id_projet(entreprise, k, num_projets[k] + i) for i in range(1, NOUVEAUX_PROJETS + 1)]
                           for k in marches},
        defaut=defaut,
        projets_en_cours=[p for p in portefeuille.projets if p.entreprise == entreprise and p.statut == m06.EN_COURS],
        projets_acheves=[p for p in portefeuille.projets if p.entreprise == entreprise and p.statut == m06.ACHEVE],
        budget=finance.budget_suivant.get(entreprise, 0) / 100,
        prix_precedent=prix_prec,
        prix_minimal={b: prix_plancher(registre, b, precedent) for b in actives},
        variation_max=float(registre.valeur("partie.max_variation_prix")),
        effectifs={b: dict(distribution.effectifs.get(b, {})) for b in actives},
        ipc=ipc,
        prix_etudes=prix_etudes,
        facteur_renforce=float(registre.valeur("m09.echantillon_renforce")["cout"]),
        couts_initiatives=couts,
    )


# ----------------------------------------------------------------------------------------
# Écriture
# ----------------------------------------------------------------------------------------
class _Tableau:
    """Feuille à un tableau : titre, consigne, en-têtes ; colonnes de saisie (blanches) ou d'information (grises)."""

    def __init__(self, classeur: Workbook, titre: str, consigne: str, colonnes: Sequence[tuple[str, str | None, bool, int]]):
        self.ws = classeur.create_sheet(titre)
        self.colonnes = colonnes  # (en-tête, format, saisie, largeur)
        self.ws["A1"] = titre
        self.ws["A1"].font = TITRE
        self.ws["A2"] = consigne
        self.ws["A2"].alignment = Alignment(wrap_text=False)
        for j, (entete, _, _, largeur) in enumerate(colonnes, start=1):
            c = self.ws.cell(LIGNE_ENTETE, j, entete)
            c.font, c.fill = ENTETE, FOND_ENTETE
            c.alignment = Alignment(wrap_text=True, vertical="center")
            self.ws.column_dimensions[get_column_letter(j)].width = largeur
        self.ws.row_dimensions[LIGNE_ENTETE].height = 48
        self.ws.freeze_panes = f"A{LIGNE_ENTETE + 1}"
        self.ligne = LIGNE_ENTETE + 1

    def ajouter(self, valeurs: Sequence[Any]) -> int:
        for j, ((_, fmt, saisie, _), v) in enumerate(zip(self.colonnes, valeurs, strict=False), start=1):
            c = self.ws.cell(self.ligne, j, v)
            c.fill = FOND_SAISIE if saisie else FOND_INFO
            if fmt:
                c.number_format = fmt
        self.ligne += 1
        return self.ligne - 1

    def liste(self, colonne: int, choix: Sequence[str], premiere: int | None = None, derniere: int | None = None) -> None:
        dv = DataValidation(type="list", formula1='"' + ",".join(choix) + '"', allow_blank=True)
        lettre = get_column_letter(colonne)
        dv.add(f"{lettre}{premiere or LIGNE_ENTETE + 1}:{lettre}{derniere or max(self.ligne - 1, LIGNE_ENTETE + 1)}")
        self.ws.add_data_validation(dv)


def _oui_non(x: bool) -> str:
    return "oui" if x else "non"


def ecrire_classeur_decisions(chemin: Path, f: Formulaire, registre: Registre) -> None:
    monde = registre.monde
    marches = monde["marches"]
    medias = list(monde["categories_media"])
    d = f.defaut
    mix, fc = d.get("mix", {}), d.get("force_commerciale", {})
    classeur = Workbook()
    lisez = classeur.active
    lisez.title = "Lisez-moi"
    nouvelles = {b: k for k, b in f.prochaines_marques.items()}  # lignes facultatives d'une marque lancée
    toutes = [*sorted(f.marques), *sorted(nouvelles)]

    def marche_de(b: str) -> str:
        return f.marques[b][0] if b in f.marques else nouvelles[b]

    def nom_de(b: str) -> str:
        return f.marques[b][1] if b in f.marques else NOUVELLE

    lignes = [
        (f"acaStrat — décisions de {f.nom_entreprise} ({f.entreprise}) pour la période {f.periode}", TITRE),
        ("", None),
        (f"Budget de la période : {f.budget:,.0f} € (hors prêt accordé par l'enseignant).".replace(",", " "), Font(bold=True)),
        ("", None),
        ("Mode d'emploi", Font(bold=True)),
        ("• Le classeur est prérempli avec vos décisions de la période précédente : sans modification, elles sont reconduites.", None),
        ("• Ne modifiez que les cellules blanches. Les cellules grises sont des informations.", None),
        ("• Montants en euros. Parts en pourcentage : chaque répartition (cibles, médias) totalise 100 % par marque.", None),
        ("• Mix : prix conseillé, plan de capacité (sièges), budget publicitaire et part de recherche publicitaire.", None),
        ((f"• Le prix varie d'au plus ±{f.variation_max * 100:.0f} % par période (au-delà, il est écrêté) ; un prix sous le "
          "prix minimal (coût de revient estimé dans le canal le moins rémunérateur) est refusé."), None),
        ("• R&D : budget des projets en cours ; nouveaux projets sur les feuilles « Nouveaux projets » (une ligne par projet).", None),
        ("• Portefeuille : lancer une marque (projet achevé requis), modifier une marque, la retirer. Une marque absente est maintenue.", None),
        ((f"• Une marque lancée reçoit l'identifiant {', '.join(f'{b} ({k})' for k, b in sorted(f.prochaines_marques.items()))} : "
          "remplissez alors ses lignes facultatives (Mix, Cibles pub, Médias, Force commerciale)."), None),
        ("• Études : écrivez « oui » dans la colonne Commander. Journal : vos prévisions (facultatif).", None),
        ("• Si le total engagé dépasse le budget, le moteur coupe les dépenses dans l'ordre publié (médias d'abord).", None),
        ("", None),
        ("Rendez le fichier sans le renommer. Il est contrôlé avant la simulation ; une erreur indique la feuille et la cellule.", None),
    ]
    for i, (texte, police) in enumerate(lignes, start=1):
        lisez.cell(i, 1, texte)
        if police:
            lisez.cell(i, 1).font = police
    lisez.column_dimensions["A"].width = 130

    # -- Mix -----------------------------------------------------------------------------
    t = _Tableau(classeur, F_MIX, "Une ligne par marque. Les lignes des marques nouvelles sont ignorées si le prix est vide.", [
        ("Marque", None, False, 11), ("Nom", None, False, 20), ("Marché", None, False, 9), ("Prix conseillé (€)", PRIX, True, 13),
        ("Prix précédent (€)", PRIX, False, 12), ("Prix minimal (€)", PRIX, False, 12),
        ("Plan de capacité (sièges)", ENTIER, True, 14), ("Budget publicitaire (€)", EUROS, True, 16),
        ("Part de recherche publicitaire", POURCENT, True, 13),
    ])
    for b in toutes:
        m = mix.get(b, {})
        pub = m.get("pub", {})
        t.ajouter([b, nom_de(b), marche_de(b), m.get("prix"), f.prix_precedent.get(b), f.prix_minimal.get(b),
                   m.get("plan_capacite", 0), pub.get("budget", 0.0), pub.get("part_recherche", 0.0)])

    # -- Cibles pub, médias --------------------------------------------------------------
    t = _Tableau(classeur, F_CIBLES, "Répartition du budget publicitaire de chaque marque entre les segments de son marché (100 %).",
                 [("Marque", None, False, 11), ("Segment", None, False, 22), ("Part", POURCENT, True, 10)])
    for b in toutes:
        parts = mix.get(b, {}).get("pub", {}).get("segments", {})
        for s in marches[marche_de(b)]["segments"]:
            t.ajouter([b, s, parts.get(s, 0.0)])
    t = _Tableau(classeur, F_MEDIAS, "Répartition du budget publicitaire de chaque marque entre les catégories de médias (100 %).",
                 [("Marque", None, False, 11), ("Média", None, False, 22), ("Part", POURCENT, True, 10)])
    for b in toutes:
        parts = mix.get(b, {}).get("pub", {}).get("medias", {})
        for s in medias:
            t.ajouter([b, s, parts.get(s, 0.0)])

    # -- Objectifs perceptuels ------------------------------------------------------------
    t = _Tableau(classeur, F_OBJECTIFS, f"Au plus {DIMENSIONS_OBJECTIFS} dimensions par marque : attribut (cible 1 à 7) ou axe de la carte "
                 "(cible −10 à +10). Dimension vide : pas d'objectif.",
                 [("Marque", None, False, 11), ("Dimension", None, True, 18), ("Cible", "0.0", True, 9), ("Dimensions possibles", None, False, 90)])
    for b in toutes:
        objectifs = list(mix.get(b, {}).get("objectifs_perceptuels", []))
        k = marches[marche_de(b)]
        possibles = "attributs : " + ", ".join(k["attributs"]) + " ; axes : " + ", ".join(k["axes_carte"])
        for i in range(DIMENSIONS_OBJECTIFS):
            o = objectifs[i] if i < len(objectifs) else {}
            t.ajouter([b, o.get("dimension"), o.get("cible"), possibles])

    # -- Force commerciale ----------------------------------------------------------------
    t = _Tableau(classeur, F_FC, "Effectifs visés (ETP) et budgets digitaux par marque. Recruter et licencier ont un coût.", [
        ("Marque", None, False, 11), ("ETP grands comptes", ENTIER, True, 12), ("ETP intégrateurs", ENTIER, True, 12),
        ("Budget app (€)", EUROS, True, 14), ("Budget direct (€)", EUROS, True, 14),
        ("Effectif actuel grands comptes", ENTIER, False, 13), ("Effectif actuel intégrateurs", ENTIER, False, 13),
    ])
    for b in toutes:
        v = fc.get(b, {})
        e = f.effectifs.get(b, {})
        t.ajouter([b, v.get("etp_grands_comptes", 0), v.get("etp_integrateurs", 0), v.get("budget_app", 0.0), v.get("budget_direct", 0.0),
                   e.get("grands_comptes"), e.get("integrateurs")])

    # -- Capacité -------------------------------------------------------------------------
    cap = d.get("capacite", {})
    t = _Tableau(classeur, F_CAPACITE, "Achat de parc GPU (unités de calcul, livré en fin de période) et ordre de priorité "
                 "des marques en cas de capacité insuffisante (rang 1 servi en premier ; vide : au prorata).",
                 [("Rubrique", None, False, 26), ("Valeur", None, True, 16)])
    ligne_parc = t.ajouter(["Achat de parc (UC)", cap.get("achat_parc_uc", 0.0)])
    t.ws.cell(ligne_parc, 2).number_format = ENTIER
    priorite = list(cap.get("priorite", []))
    for i in range(max(len(f.marques), len(priorite)) + 1):
        t.ajouter([f"Priorité {i + 1}", priorite[i] if i < len(priorite) else None])

    # -- R&D en cours ---------------------------------------------------------------------
    budgets = {p["projet"]: p.get("budget", 0.0) for p in d.get("rd", [])}
    t = _Tableau(classeur, F_RD, "Projets en cours. Budget de la période ; étude de faisabilité (sans budget de développement) ; "
                 "abandon ; estimation immédiate du budget restant.", [
        ("Projet", None, False, 13), ("Nom", None, False, 20), ("Marché", None, False, 9), ("Dépense cumulée (€)", EUROS, False, 15),
        ("Budget de la période (€)", EUROS, True, 15), ("Faisabilité", None, True, 11), ("Abandon", None, True, 10),
        ("Estimation immédiate", None, True, 12), ("Spécification", None, False, 70),
    ])
    for p in f.projets_en_cours:
        spec = ", ".join(f"{k} {v:g}" for k, v in p.attributs.items())
        t.ajouter([p.id, p.nom, p.marche, p.depense / 100, budgets.get(p.id, 0.0), "non", "non", "non", spec])
    for c in (6, 7, 8):
        t.liste(c, ["oui", "non"], derniere=max(t.ligne - 1, LIGNE_ENTETE + 1))

    # -- Nouveaux projets (une feuille par marché) ------------------------------------------
    for k, spec in marches.items():
        attributs = spec["attributs"]
        colonnes = [("Projet", None, True, 13), ("Nom du projet", None, True, 20)]
        colonnes += [(f"{a['nom']} ({a['plage'][0]:g}–{a['plage'][1]:g})", "0.##", True, 13) for a in attributs.values()]
        colonnes += [("Intensité visée (« minimale » ou UC)", None, True, 14), ("Budget de la période (€)", EUROS, True, 15),
                     ("Faisabilité", None, True, 11), ("Estimation immédiate", None, True, 12)]
        t = _Tableau(classeur, nom_feuille_projets(k), f"Nouveaux projets sur {spec['nom']}. Ligne sans nom : ignorée. "
                     f"Identifiant de la forme {m06.id_projet(f.entreprise, k, 1)}.", colonnes)
        for ident in f.prochains_projets[k]:
            t.ajouter([ident, None, *([None] * len(attributs)), "minimale", 0, "non", "non"])
        n = len(colonnes)
        t.liste(n - 1, ["oui", "non"])
        t.liste(n, ["oui", "non"])

    # -- Portefeuille ------------------------------------------------------------------------
    t = _Tableau(classeur, F_PORTEFEUILLE, "Opérations de la période. Lancer : projet achevé, nom et marché (identifiant attribué). "
                 "Modifier : marque et projet achevé. Retirer : marque.", [
        ("Action", None, True, 11), ("Marque", None, True, 11), ("Projet", None, True, 13), ("Nom de la marque", None, True, 20),
        ("Marché", None, True, 10),
    ])
    for _ in range(LIGNES_PORTEFEUILLE):
        t.ajouter([None] * 5)
    t.liste(1, ["lancer", "modifier", "retirer"])
    t.liste(5, list(marches))
    ligne = t.ligne + 1
    t.ws.cell(ligne, 1, "Projets achevés disponibles").font = Font(bold=True)
    for p in f.projets_acheves:
        ligne += 1
        spec = ", ".join(f"{k} {v:g}" for k, v in p.attributs.items())
        for j, v in enumerate([p.id, p.nom, p.marche, spec], start=1):
            t.ws.cell(ligne, j, v).fill = FOND_INFO

    # -- Études ---------------------------------------------------------------------------------
    t = _Tableau(classeur, F_ETUDES, f"Commander : « oui ». Échantillon renforcé (E1, E2, E5, E7) : prix × {f.facteur_renforce:g}.", [
        ("Étude", None, False, 7), ("Intitulé", None, False, 34), ("Marché", None, False, 9), ("Prix (€)", EUROS, False, 12),
        ("Commander", None, True, 11), ("Renforcé", None, True, 10),
    ])
    for e in ETUDES:
        for k in marches:
            t.ajouter([e, NOMS_ETUDES[e], k, f.prix_etudes.get((e, k)), "non", "non" if e in ETUDES_RENFORCABLES else None])
    t.liste(5, ["oui", "non"])
    t.liste(6, ["oui", "non"])

    # -- Initiatives -----------------------------------------------------------------------------
    maximum = int(registre.valeur("partie.max_initiatives"))
    t = _Tableau(classeur, F_INITIATIVES, f"Au plus {maximum} initiatives. Coûts : "
                 + " ; ".join(f"{c} {v}" for c, v in sorted(f.couts_initiatives.items())) + ".",
                 [("Initiative", None, True, 24), ("Marque", None, True, 11)])
    for i in range(maximum):
        ini = d.get("initiatives", [])
        t.ajouter([ini[i]["type"], ini[i]["marque"]] if i < len(ini) else [None, None])
    t.liste(1, sorted(f.couts_initiatives))

    # -- Journal ----------------------------------------------------------------------------------
    t = _Tableau(classeur, F_JOURNAL, "Facultatif : vos prévisions pour cette période, comparées au réalisé dans le rapport. "
                 "Parts en pourcentage ; contribution nette en euros.", [
        ("Indicateur", None, True, 18), ("Marque", None, True, 11), ("Valeur prévue", "#,##0.##", True, 15),
        ("Borne basse", "#,##0.##", True, 13), ("Borne haute", "#,##0.##", True, 13),
    ])
    for _ in range(LIGNES_JOURNAL):
        t.ajouter([None] * 5)
    t.liste(1, list(INDICATEURS_JOURNAL))

    meta = classeur.create_sheet(F_META)
    for i, (cle, valeur) in enumerate([("format", FORMAT_CLASSEUR), ("entreprise", f.entreprise), ("periode", f.periode),
                                       ("empreinte_precedente", f.empreinte)], start=1):
        meta.cell(i, 1, cle)
        meta.cell(i, 2, valeur)
    meta.sheet_state = "hidden"
    lisez.cell(1, 1).comment = Comment("Généré par acaStrat.", "acaStrat")
    mise_en_page(classeur)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    classeur.save(chemin)


# ----------------------------------------------------------------------------------------
# Lecture
# ----------------------------------------------------------------------------------------
@dataclasses.dataclass
class Lecture:
    entreprise: str
    periode: int
    empreinte: str
    decisions: dict[str, Any]
    journal: dict[str, Any] | None
    cellules: dict[str, str]  # chemin du schéma -> « Feuille!B4 »

    def localiser(self, erreur: ErreurDecision) -> str:
        """Message d'une erreur de l'étape 0 rapporté à la cellule du classeur la plus précise."""
        chemin = erreur.chemin
        while chemin and chemin not in self.cellules:
            coupe = max(chemin.rfind("."), chemin.rfind("["))
            chemin = chemin[:coupe] if coupe > 0 else ""
        lieu = self.cellules.get(chemin)
        return f"{_lieu(lieu)} : {erreur.message}" if lieu else str(erreur)


def _lieu(ref: str) -> str:
    feuille, cellule = ref.rsplit("!", 1)
    if re.fullmatch(r"[A-Z]+\d+", cellule):
        return f"feuille « {feuille} », cellule {cellule}"
    return f"feuille « {feuille} »" if cellule == "tableau" else f"feuille « {feuille} » ({cellule})"


class _Lecteur:
    def __init__(self, classeur: Any):
        self.classeur = classeur
        self.erreurs: list[str] = []
        self.cellules: dict[str, str] = {}

    def feuille(self, nom: str) -> Any:
        if nom not in self.classeur.sheetnames:
            self.erreurs.append(f"feuille « {nom} » absente : utilisez le classeur fourni sans renommer ses feuilles")
            return None
        return self.classeur[nom]

    def lignes(self, nom: str) -> list[tuple[int, list[Any]]]:
        ws = self.feuille(nom)
        if ws is None:
            return []
        return [(i, [c for c in row]) for i, row in enumerate(ws.iter_rows(min_row=LIGNE_ENTETE + 1, values_only=True),
                                                             start=LIGNE_ENTETE + 1)]

    def ref(self, feuille: str, ligne: int, colonne: int) -> str:
        return f"{feuille}!{get_column_letter(colonne)}{ligne}"

    def erreur(self, feuille: str, ligne: int, colonne: int, message: str) -> None:
        self.erreurs.append(f"{_lieu(self.ref(feuille, ligne, colonne))} : {message}")

    def nombre(self, v: Any, feuille: str, ligne: int, colonne: int, pourcent: bool = False, defaut: float | None = 0.0) -> float | None:
        if v is None or (isinstance(v, str) and not v.strip()):
            return defaut
        if isinstance(v, bool):
            self.erreur(feuille, ligne, colonne, "un nombre est attendu")
            return defaut
        if isinstance(v, (int, float)):
            return float(v)
        texte = str(v).strip().replace(" ", "").replace("\xa0", "").replace(" ", "").replace("€", "")
        en_pourcent = texte.endswith("%")
        texte = texte.rstrip("%").replace(",", ".")
        try:
            x = float(texte)
        except ValueError:
            self.erreur(feuille, ligne, colonne, f"un nombre est attendu (lu : « {v} »)")
            return defaut
        return x / 100 if en_pourcent and pourcent else x

    def booleen(self, v: Any, feuille: str, ligne: int, colonne: int) -> bool:
        if isinstance(v, bool):
            return v
        texte = "" if v is None else str(v).strip().lower()
        if texte in OUI:
            return True
        if texte in NON:
            return False
        self.erreur(feuille, ligne, colonne, f"« oui » ou « non » attendu (lu : « {v} »)")
        return False

    @staticmethod
    def texte(v: Any) -> str:
        return "" if v is None else str(v).strip()


def _entier(x: float | None) -> int | float | None:
    return int(x) if x is not None and float(x).is_integer() else x


def lire_classeur_decisions(chemin: Path, registre: Registre) -> Lecture:
    """Relit un classeur de décisions. Lève `ErreurClasseur` avec toutes les erreurs de saisie trouvées."""
    try:
        classeur = load_workbook(chemin, data_only=True)
    except Exception as exc:
        raise ErreurClasseur([f"{chemin.name} : classeur illisible ({exc})"]) from exc
    lr = _Lecteur(classeur)
    meta = lr.feuille(F_META)
    if meta is None:
        raise ErreurClasseur([f"{chemin.name} : ce n'est pas un classeur de décisions acaStrat (feuille masquée « {F_META} » absente)"])
    infos = {meta.cell(i, 1).value: meta.cell(i, 2).value for i in range(1, 5)}
    if infos.get("format") != FORMAT_CLASSEUR:
        raise ErreurClasseur([f"{chemin.name} : format de classeur non pris en charge ({infos.get('format')!r})"])
    entreprise, periode = str(infos["entreprise"]), int(infos["periode"])
    monde = registre.monde
    marches = monde["marches"]
    cellules = lr.cellules

    # -- Mix ---------------------------------------------------------------------------------
    mix: dict[str, Any] = {}
    marche_de: dict[str, str] = {}
    for i, v in lr.lignes(F_MIX):
        b = lr.texte(v[0])
        if not b:
            continue
        marche_de[b] = lr.texte(v[2])
        if v[3] is None and lr.texte(v[1]) == NOUVELLE:
            continue  # marque nouvelle non lancée
        mix[b] = {
            "prix": lr.nombre(v[3], F_MIX, i, 4, defaut=None),
            "plan_capacite": _entier(lr.nombre(v[6], F_MIX, i, 7)),
            "pub": {"budget": lr.nombre(v[7], F_MIX, i, 8), "part_recherche": lr.nombre(v[8], F_MIX, i, 9, pourcent=True)},
            "objectifs_perceptuels": [],
        }
        cellules[f"mix.{b}"] = lr.ref(F_MIX, i, 1)
        cellules[f"mix.{b}.prix"] = lr.ref(F_MIX, i, 4)
        cellules[f"mix.{b}.plan_capacite"] = lr.ref(F_MIX, i, 7)
        cellules[f"mix.{b}.pub"] = lr.ref(F_MIX, i, 8)
        cellules[f"mix.{b}.pub.budget"] = lr.ref(F_MIX, i, 8)
        cellules[f"mix.{b}.pub.part_recherche"] = lr.ref(F_MIX, i, 9)

    def repartition(feuille: str, cle: str) -> None:
        parts: dict[str, dict[str, float]] = {}
        premieres: dict[str, int] = {}
        for i, v in lr.lignes(feuille):
            b, s = lr.texte(v[0]), lr.texte(v[1])
            if not b or not s:
                continue
            x = lr.nombre(v[2], feuille, i, 3, pourcent=True) or 0.0
            premieres.setdefault(b, i)
            cellules[f"mix.{b}.pub.{cle}.{s}"] = lr.ref(feuille, i, 3)
            if x:
                parts.setdefault(b, {})[s] = x
        for b, i in premieres.items():
            cellules[f"mix.{b}.pub.{cle}"] = f"{feuille}!lignes de {b}"
            if b in mix:
                mix[b]["pub"][cle] = parts.get(b, {})
                total = sum(parts.get(b, {}).values())
                if parts.get(b) and abs(total - 1.0) > TOLERANCE_SAISIE:
                    pct = f"{total * 100:.1f}".replace(".", ",")
                    lr.erreurs.append(f"feuille « {feuille} », marque {b} : la répartition totalise {pct} % au lieu de 100 %")
                elif parts.get(b):
                    mix[b]["pub"][cle] = {s: x / total for s, x in parts[b].items()}  # arrondi de saisie
            elif parts.get(b):
                lr.erreur(feuille, i, 3, f"répartition saisie pour {b}, qui n'a pas de ligne remplie dans « {F_MIX} »")

    repartition(F_CIBLES, "segments")
    repartition(F_MEDIAS, "medias")
    for b in mix:
        mix[b]["pub"].setdefault("segments", {})
        mix[b]["pub"].setdefault("medias", {})

    for i, v in lr.lignes(F_OBJECTIFS):
        b, dim = lr.texte(v[0]), lr.texte(v[1])
        if not b or not dim:
            continue
        if b not in mix:
            lr.erreur(F_OBJECTIFS, i, 2, f"objectif pour {b}, qui n'a pas de ligne remplie dans « {F_MIX} »")
            continue
        k = len(mix[b]["objectifs_perceptuels"])
        mix[b]["objectifs_perceptuels"].append({"dimension": dim, "cible": lr.nombre(v[2], F_OBJECTIFS, i, 3, defaut=None)})
        cellules[f"mix.{b}.objectifs_perceptuels"] = lr.ref(F_OBJECTIFS, i, 2)
        cellules[f"mix.{b}.objectifs_perceptuels[{k}]"] = lr.ref(F_OBJECTIFS, i, 2)
        cellules[f"mix.{b}.objectifs_perceptuels[{k}].dimension"] = lr.ref(F_OBJECTIFS, i, 2)
        cellules[f"mix.{b}.objectifs_perceptuels[{k}].cible"] = lr.ref(F_OBJECTIFS, i, 3)

    # -- Force commerciale -------------------------------------------------------------------
    fc: dict[str, Any] = {}
    champs = ("etp_grands_comptes", "etp_integrateurs", "budget_app", "budget_direct")
    for i, v in lr.lignes(F_FC):
        b = lr.texte(v[0])
        if not b:
            continue
        valeurs = [lr.nombre(v[j], F_FC, i, j + 1) for j in range(1, 5)]
        if b not in mix:
            if any(valeurs):
                lr.erreur(F_FC, i, 2, f"force commerciale saisie pour {b}, qui n'a pas de ligne remplie dans « {F_MIX} »")
            continue
        fc[b] = {c: (_entier(x) if c.startswith("etp") else x) for c, x in zip(champs, valeurs, strict=True)}
        cellules[f"force_commerciale.{b}"] = lr.ref(F_FC, i, 1)
        for j, c in enumerate(champs, start=2):
            cellules[f"force_commerciale.{b}.{c}"] = lr.ref(F_FC, i, j)

    # -- Capacité -----------------------------------------------------------------------------
    achat, priorite = 0.0, []
    for i, v in lr.lignes(F_CAPACITE):
        rubrique = lr.texte(v[0])
        if rubrique.startswith("Achat"):
            achat = lr.nombre(v[1], F_CAPACITE, i, 2) or 0.0
            cellules["capacite.achat_parc_uc"] = lr.ref(F_CAPACITE, i, 2)
        elif rubrique.startswith("Priorité") and lr.texte(v[1]):
            priorite.append(lr.texte(v[1]))
            cellules["capacite.priorite"] = lr.ref(F_CAPACITE, i, 2)

    # -- R&D ------------------------------------------------------------------------------------
    rd: list[dict[str, Any]] = []
    estimations: list[str] = []
    for i, v in lr.lignes(F_RD):
        ident = lr.texte(v[0])
        if not ident:
            continue
        p = {"projet": ident, "budget": lr.nombre(v[4], F_RD, i, 5), "faisabilite": lr.booleen(v[5], F_RD, i, 6),
             "abandon": lr.booleen(v[6], F_RD, i, 7)}
        if lr.booleen(v[7], F_RD, i, 8):
            estimations.append(ident)
            cellules[f"estimations_immediates[{len(estimations) - 1}]"] = lr.ref(F_RD, i, 8)
        if not p["budget"] and not p["faisabilite"] and not p["abandon"]:
            continue  # projet laissé en attente ce tour
        k = len(rd)
        rd.append(p)
        cellules[f"rd[{k}]"] = lr.ref(F_RD, i, 1)
        for c, j in (("projet", 1), ("budget", 5), ("faisabilite", 6), ("abandon", 7)):
            cellules[f"rd[{k}].{c}"] = lr.ref(F_RD, i, j)
    for k_marche, spec in marches.items():
        feuille = nom_feuille_projets(k_marche)
        attributs = list(spec["attributs"])
        n = len(attributs)
        for i, v in lr.lignes(feuille):
            ident, nom = lr.texte(v[0]), lr.texte(v[1])
            if not nom:
                continue
            visee_brute = v[2 + n]
            visee: Any = "minimale"
            if visee_brute is not None and lr.texte(visee_brute).lower() not in ("", "minimale", "min"):
                visee = lr.nombre(visee_brute, feuille, i, 3 + n, defaut=None)
            p = {"projet": ident, "nouveau": True, "nom": nom, "marche": k_marche,
                 "x": {a: lr.nombre(v[2 + j], feuille, i, 3 + j, defaut=None) for j, a in enumerate(attributs)},
                 "intensite_visee": visee, "budget": lr.nombre(v[3 + n], feuille, i, 4 + n),
                 "faisabilite": lr.booleen(v[4 + n], feuille, i, 5 + n)}
            p["x"] = {a: x for a, x in p["x"].items() if x is not None}
            k = len(rd)
            rd.append(p)
            if lr.booleen(v[5 + n], feuille, i, 6 + n):
                estimations.append(ident)
                cellules[f"estimations_immediates[{len(estimations) - 1}]"] = lr.ref(feuille, i, 6 + n)
            cellules[f"rd[{k}]"] = lr.ref(feuille, i, 1)
            for c, j in (("projet", 1), ("nom", 2), ("marche", 1), ("x", 3), ("intensite_visee", 3 + n), ("budget", 4 + n),
                         ("faisabilite", 5 + n)):
                cellules[f"rd[{k}].{c}"] = lr.ref(feuille, i, j)
            for j, a in enumerate(attributs):
                cellules[f"rd[{k}].x.{a}"] = lr.ref(feuille, i, 3 + j)
    cellules.setdefault("rd", f"{F_RD}!tableau")
    cellules.setdefault("estimations_immediates", f"{F_RD}!colonne Estimation immédiate")

    # -- Portefeuille ------------------------------------------------------------------------------
    portefeuille = []
    for i, v in lr.lignes(F_PORTEFEUILLE):
        action = lr.texte(v[0]).lower()
        if not action:
            continue
        if action == "projets achevés disponibles":
            break
        op: dict[str, Any] = {"action": action}
        for c, j in (("marque", 1), ("projet", 2), ("nom", 3), ("marche", 4)):
            if lr.texte(v[j]):
                op[c] = lr.texte(v[j])
        k = len(portefeuille)
        portefeuille.append(op)
        cellules[f"portefeuille[{k}]"] = lr.ref(F_PORTEFEUILLE, i, 1)
        for c, j in (("action", 1), ("marque", 2), ("projet", 3), ("nom", 4), ("marche", 5)):
            cellules[f"portefeuille[{k}].{c}"] = lr.ref(F_PORTEFEUILLE, i, j)
    cellules.setdefault("portefeuille", f"{F_PORTEFEUILLE}!tableau")

    # -- Études ------------------------------------------------------------------------------------
    etudes = []
    for i, v in lr.lignes(F_ETUDES):
        if not lr.texte(v[0]) or not lr.booleen(v[4], F_ETUDES, i, 5):
            continue
        renforce = lr.booleen(v[5], F_ETUDES, i, 6)
        k = len(etudes)
        etudes.append({"type": lr.texte(v[0]), "marche": lr.texte(v[2]), "renforce": renforce})
        cellules[f"etudes[{k}]"] = lr.ref(F_ETUDES, i, 5)
        cellules[f"etudes[{k}].renforce"] = lr.ref(F_ETUDES, i, 6)

    # -- Initiatives --------------------------------------------------------------------------------
    initiatives = []
    for i, v in lr.lignes(F_INITIATIVES):
        if not lr.texte(v[0]):
            continue
        k = len(initiatives)
        initiatives.append({"type": lr.texte(v[0]), "marque": lr.texte(v[1])})
        cellules[f"initiatives[{k}]"] = lr.ref(F_INITIATIVES, i, 1)
        cellules[f"initiatives[{k}].type"] = lr.ref(F_INITIATIVES, i, 1)
        cellules[f"initiatives[{k}].marque"] = lr.ref(F_INITIATIVES, i, 2)
    cellules.setdefault("initiatives", f"{F_INITIATIVES}!tableau")

    # -- Journal ------------------------------------------------------------------------------------
    previsions = []
    for i, v in lr.lignes(F_JOURNAL):
        indicateur = lr.texte(v[0])
        if not indicateur:
            continue
        if indicateur not in INDICATEURS_JOURNAL:
            lr.erreur(F_JOURNAL, i, 1, f"indicateur inconnu ({', '.join(INDICATEURS_JOURNAL)})")
            continue
        part = indicateur.startswith("part")
        valeurs = [lr.nombre(v[j], F_JOURNAL, i, j + 1, pourcent=part, defaut=None) for j in (2, 3, 4)]
        if part:  # « 25 » saisi pour 25 % dans une cellule sans format
            valeurs = [x / 100 if x is not None and x > 1 else x for x in valeurs]
        if valeurs[0] is None:
            lr.erreur(F_JOURNAL, i, 3, "valeur prévue manquante")
            continue
        marque = lr.texte(v[1]) or None
        if indicateur != "contribution_nette" and not marque:
            lr.erreur(F_JOURNAL, i, 2, "marque obligatoire pour cet indicateur")
            continue
        p: dict[str, Any] = {"indicateur": indicateur, "valeur": valeurs[0]}
        if marque and indicateur != "contribution_nette":
            p["marque"] = marque
        if valeurs[1] is not None and valeurs[2] is not None:
            if valeurs[1] > valeurs[2]:
                lr.erreur(F_JOURNAL, i, 4, "la borne basse dépasse la borne haute")
                continue
            p["intervalle"] = [valeurs[1], valeurs[2]]
        previsions.append(p)

    if lr.erreurs:
        raise ErreurClasseur([f"{chemin.name} — {e}" for e in lr.erreurs])
    decisions = {"entreprise": entreprise, "portefeuille": portefeuille, "rd": rd, "estimations_immediates": estimations,
                 "mix": mix, "force_commerciale": fc, "capacite": {"achat_parc_uc": achat, "priorite": priorite},
                 "initiatives": initiatives, "etudes": etudes}
    return Lecture(entreprise, periode, str(infos["empreinte_precedente"]), decisions,
                   {"previsions": previsions} if previsions else None, cellules)
