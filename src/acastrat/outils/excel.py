"""Export Excel des rapports d'une partie (M08, incrément E7).

Le classeur est une vue de la console enseignant : il contient aussi le grand livre.
Montants en euros (deux décimales), arrondis du centime du moteur.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ..engine.etat import EtatPeriode

EUROS = '#,##0.00 "€"'
ENTIER = "#,##0"
DECIMAL = "0.00"
POURCENT = "0.0 %"
ENTETE = Font(bold=True, color="FFFFFF")
FOND_ENTETE = PatternFill("solid", fgColor="2F4F6F")

LIGNES_CR = (
    ("chiffre_affaires", "Chiffre d'affaires"),
    ("cout_service", "Coût de service"),
    ("contribution_avant_marketing", "Contribution avant marketing"),
    ("marketing", "Marketing et commercial"),
    ("contribution_apres_marketing", "Contribution après marketing"),
)
LIGNES_DIVISION = (
    ("chiffre_affaires", "Chiffre d'affaires"),
    ("contribution_apres_marketing", "Contribution après marketing"),
    ("recrutement_licenciement", "Recrutements et licenciements"),
    ("etudes", "Études de marché"),
    ("rd", "R&D"),
    ("capacite_inutilisee", "Capacité inutilisée"),
    ("interets", "Intérêts"),
    ("exceptionnels", "Éléments exceptionnels"),
    ("contribution_nette", "Contribution nette"),
)


def _euros(centimes: int) -> float:
    return centimes / 100


def _feuille(classeur: Workbook, titre: str, entetes: Sequence[str], formats: Mapping[int, str] | None = None) -> Any:
    ws = classeur.create_sheet(titre)
    ws.append(list(entetes))
    for c in ws[1]:
        c.font, c.fill = ENTETE, FOND_ENTETE
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = "A2"
    ws._formats = dict(formats or {})  # appliqués à la fin
    return ws


def _finir(ws: Any) -> None:
    for col, fmt in ws._formats.items():
        for (cellule,) in ws.iter_rows(min_row=2, min_col=col, max_col=col):
            cellule.number_format = fmt
    for i, colonne in enumerate(ws.iter_cols(min_row=1, max_row=min(ws.max_row, 200)), start=1):
        largeur = max(len(str(c.value)) if c.value is not None else 0 for c in colonne)
        ws.column_dimensions[get_column_letter(i)].width = min(max(10, largeur + 2), 48)
    ws.auto_filter.ref = ws.dimensions


def ecrire_classeur(chemin: Path, etats: Sequence[EtatPeriode], final: Mapping[str, Mapping[str, Any]] | None = None) -> None:
    """Écrit le classeur des rapports. `final` : indice de fin de partie (`m08_finance.indice_final`)."""
    classeur = Workbook()
    classeur.remove(classeur.active)
    _indice(classeur, etats, final or {})
    _comptes(classeur, etats)
    _marques(classeur, etats)
    _prets(classeur, etats)
    _validations(classeur, etats)
    _grand_livre(classeur, etats)
    classeur.save(chemin)


def _indice(classeur: Workbook, etats: Sequence[EtatPeriode], final: Mapping[str, Mapping[str, Any]]) -> None:
    ws = _feuille(
        classeur, "Indice",
        ["Période", "Entreprise", "Indice", "R1 Contribution", "R2 Part en valeur", "R3 Croissance", "R4 Renouvellement",
         "Chiffre d'affaires", "Contribution nette", "Contribution nette (€ de la période 0)", "Budget de la période", "Budget suivant (hors prêts)"],
        {3: "0", 4: DECIMAL, 5: DECIMAL, 6: DECIMAL, 7: DECIMAL, 8: EUROS, 9: EUROS, 10: EUROS, 11: EUROS, 12: EUROS},
    )
    for e in etats[1:]:
        fin, ipc = e.sous_etat("finance"), e.sous_etat("env").ipc
        for f in sorted(fin.indice):
            r = fin.composantes_indice[f]
            ws.append([
                e.periode, f, fin.indice[f], r["contribution"], r["part_valeur"], r["croissance"], r["renouvellement"],
                _euros(fin.chiffre_affaires[f]), _euros(fin.contribution_nette[f]), _euros(fin.contribution_nette[f]) / ipc,
                _euros(fin.budget_courant.get(f, 0)), _euros(fin.budget_suivant[f]),
            ])
    for f, v in sorted(final.items()):
        r = v["composantes"]
        ws.append([f"final ({etats[-1].periode})", f, v["indice"], r["contribution"], r["part_valeur"], r["croissance"], r["renouvellement"]])
    _finir(ws)


def _comptes(classeur: Workbook, etats: Sequence[EtatPeriode]) -> None:
    ws = _feuille(classeur, "Compte de résultat", ["Période", "Entreprise", "Niveau", "Périmètre", "Ligne", "Montant"], {6: EUROS})
    for e in etats[1:]:
        for f, cr in sorted(e.sous_etat("finance").comptes.items()):
            for niveau, blocs in (("marque", cr.par_marque), ("marché", cr.par_marche)):
                for cle, lignes in sorted(blocs.items()):
                    for ligne, libelle in LIGNES_CR:
                        ws.append([e.periode, f, niveau, cle, libelle, _euros(lignes.get(ligne, 0))])
            for ligne, libelle in LIGNES_DIVISION:
                ws.append([e.periode, f, "division", f, libelle, _euros(cr.division.get(ligne, 0))])
    _finir(ws)


def _marques(classeur: Workbook, etats: Sequence[EtatPeriode]) -> None:
    ws = _feuille(
        classeur, "Marques",
        ["Période", "Marque", "Nom", "Entreprise", "Marché", "Projet", "Prix", "Notoriété moyenne", "Ventes (sièges)",
         "Part en volume", "Ventes perdues", "Plan de capacité", "Coût de service par siège", "Chiffre d'affaires",
         "Contribution après marketing"],
        {7: EUROS, 8: POURCENT, 9: ENTIER, 10: POURCENT, 11: ENTIER, 12: ENTIER, 13: EUROS, 14: EUROS, 15: EUROS},
    )
    for e in etats[1:]:
        marche, fin = e.sous_etat("marche"), e.sous_etat("finance")
        population = e.sous_etat("demande").population
        notoriete = e.sous_etat("communication").notoriete
        cap = e.sous_etat("capacite")
        actives = sorted(e.sous_etat("portefeuille").actives(), key=lambda m: m.id)
        ventes = {b: sum(sum(c.values()) for c in segs.values()) for b, segs in marche.ventes.items()}
        par_marche: dict[str, float] = {}
        for m in actives:
            par_marche[m.marche] = par_marche.get(m.marche, 0.0) + ventes.get(m.id, 0.0)
        for m in actives:
            mix = e.decisions_appliquees[m.entreprise].formulaires["mix"][m.id]
            a = notoriete.get(m.id, {})
            poids = sum(population[s] for s in a)
            lignes = fin.comptes[m.entreprise].par_marque.get(m.id, {})
            ws.append([
                e.periode, m.id, m.nom, m.entreprise, m.marche, m.projet, mix["prix"],
                sum(population[s] * v for s, v in a.items()) / poids if poids else 0.0,
                ventes.get(m.id, 0.0), ventes.get(m.id, 0.0) / par_marche[m.marche] if par_marche[m.marche] else 0.0,
                marche.ventes_perdues.get(m.id, 0.0), mix["plan_capacite"], cap.cout_unitaire.get(m.id, 0.0),
                _euros(lignes.get("chiffre_affaires", 0)), _euros(lignes.get("contribution_apres_marketing", 0)),
            ])
    _finir(ws)


def _prets(classeur: Workbook, etats: Sequence[EtatPeriode]) -> None:
    ws = _feuille(classeur, "Prêts", ["Prêt", "Entreprise", "Principal", "Taux", "Durée", "Période", "Intérêts", "Principal remboursé"],
                  {3: EUROS, 4: POURCENT, 7: EUROS, 8: EUROS})
    for p in etats[-1].sous_etat("finance").prets:
        for l in p["echeancier"]:
            ws.append([p["id"], p["entreprise"], _euros(p["principal"]), p["taux"], p["duree"], l["periode"],
                       _euros(l["interets"]), _euros(l["principal"])])
    _finir(ws)


def _validations(classeur: Workbook, etats: Sequence[EtatPeriode]) -> None:
    ws = _feuille(
        classeur, "Coupes et écrêtages",
        ["Période", "Entreprise", "Nature", "Objet", "Prix demandé", "Prix appliqué", "Montant coupé", "Motif"],
        {5: EUROS, 6: EUROS, 7: EUROS},
    )
    for e in etats[1:]:
        for f, v in sorted(e.validations.items()):
            for c in v.coupes:
                ws.append([e.periode, f, "coupe", c["ref"], None, None, _euros(c["montant"]), c["categorie"]])
            for x in v.ecretages:
                ws.append([e.periode, f, "prix", x["marque"], x["demande"], x["applique"], None, x.get("motif", "")])
    _finir(ws)


def _grand_livre(classeur: Workbook, etats: Sequence[EtatPeriode]) -> None:
    ws = _feuille(classeur, "Grand livre", ["Période", "Entreprise", "Débit", "Crédit", "Montant", "Marque", "Module", "Libellé"], {5: EUROS})
    for e in etats[1:]:
        for x in e.ecritures:
            ws.append([x.periode, x.entreprise, x.debit, x.credit, _euros(x.montant), x.marque or "", x.module, x.libelle])
    _finir(ws)
