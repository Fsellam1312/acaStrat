"""Rapport d'équipe au format Excel (jalon PP1 ; journal D29).

Lecture tabulaire de ce que l'équipe reçoit en fin de période (`equipes.ecrire_sorties_equipes`) : rien d'autre
que sa vue 𝓘_{F,t}. Le classeur de la période t reprend l'historique des périodes 0 à t (actualités, comptes,
opérations, décomposition) et le détail de la seule période t (études livrées, projets, coach, contrôle).
Montants en euros ; les comptes du moteur, en centimes, sont convertis.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

EUROS = '#,##0 "€"'
PRIX = '#,##0.00 "€"'
ENTIER = "#,##0"
DECIMAL = "#,##0.00"
FIN = "0.000"
POURCENT = "0.0 %"
ENTETE = Font(bold=True, color="FFFFFF")
FOND_ENTETE = PatternFill("solid", fgColor="2F4F6F")
TITRE = Font(bold=True, size=14)
SOUS_TITRE = Font(bold=True, size=11)
CLES_POURCENT = {"p", "ic", "assistee", "spontanee", "assistee_ic", "spontanee_ic", "part_volume", "part_valeur", "couverture",
                 "utilisation", "inflation", "croissance_pib", "croissance_pib_suivante"}
CLES_EUROS = {"budget", "valeur", "montant", "chiffre_affaires", "contribution_nette", "taille_valeur"}
LIBELLES = {
    "periode": "Période", "entreprise": "Entreprise", "marque": "Marque", "marche": "Marché", "nom": "Nom", "segment": "Segment",
    "chiffre_affaires": "Chiffre d'affaires", "contribution_nette": "Contribution nette", "indice": "Indice", "prix": "Prix",
    "sieges": "Sièges", "part_volume": "Part en volume", "part_valeur": "Part en valeur", "valeur": "Valeur",
    "taille_sieges": "Taille (sièges)", "taille_valeur": "Taille (valeur)", "rubrique": "Rubrique", "gravite": "Gravité",
    "message": "Message", "voir": "Voir", "cout_service": "Coût de service", "marketing": "Marketing et commercial",
    "contribution_avant_marketing": "Contribution avant marketing", "contribution_apres_marketing": "Contribution après marketing",
    "publicite_media": "Publicité (médias)", "recherche_publicitaire": "Recherche publicitaire", "statut": "Statut",
    "nouvelle": "Nouvelle", "modifiee": "Modifiée", "depense": "Dépense cumulée", "id": "Projet", "projet": "Projet",
    "avant": "Période précédente", "herite": "Dynamique héritée", "decisions": "Vos décisions", "concurrents": "Concurrents",
    "environnement": "Environnement", "apres": "Cette période", "objet": "Objet", "indicateur": "Indicateur",
}
ENTIERS = ("ventes", "sieges", "taille_sieges", "n", "plan_capacite", "cumul_experience")
RUBRIQUES = ("chiffre_affaires", "cout_service", "contribution_avant_marketing", "publicite_media", "recherche_publicitaire",
             "force_commerciale", "budget_app", "budget_direct", "initiatives", "marketing", "contribution_apres_marketing")
RUBRIQUES_DIVISION = ("chiffre_affaires", "contribution_apres_marketing", "recrutement_licenciement", "etudes", "rd",
                      "capacite_inutilisee", "interets", "exceptionnels", "contribution_nette")


def mise_en_page(classeur: Workbook) -> None:
    """Impression : paysage, une page de large (partie papier)."""
    for ws in classeur.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0


def _format(cle: str, v: Any) -> str | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if cle in CLES_POURCENT or cle.startswith("part") or cle.endswith(("_ic", "(bas)", "(haut)")):
        base = cle.replace(" (bas)", "").replace(" (haut)", "")
        if base in CLES_POURCENT or base.startswith("part") or base.endswith("_ic"):
            return POURCENT
    if cle.split(".")[0] in ENTIERS:
        return ENTIER
    if cle in CLES_EUROS:
        return EUROS
    if cle.startswith("prix"):
        return PRIX
    if isinstance(v, int) or float(v).is_integer():
        return ENTIER
    return DECIMAL if abs(v) >= 10 else FIN


def _cellule(v: Any) -> Any:
    if isinstance(v, (Mapping, list, tuple)):
        return json.dumps(v, ensure_ascii=False, sort_keys=True)
    return v


def _aplatir(r: Mapping[str, Any]) -> dict[str, Any]:
    """Un enregistrement : intervalles [bas, haut] en deux colonnes, dictionnaires d'un niveau en colonnes « clé.sous-clé »."""
    sortie: dict[str, Any] = {}
    for k, v in r.items():
        if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            sortie[f"{k} (bas)"], sortie[f"{k} (haut)"] = v
        elif isinstance(v, Mapping) and all(not isinstance(x, (Mapping, list, tuple)) for x in v.values()):
            for sk, sv in v.items():
                sortie[f"{k}.{sk}"] = sv
        else:
            sortie[k] = v
    return sortie


class _Feuille:
    def __init__(self, classeur: Workbook, titre: str, sous_titre: str | None = None):
        self.ws = classeur.create_sheet(titre)
        self.ws["A1"] = titre
        self.ws["A1"].font = TITRE
        self.ligne = 2
        if sous_titre:
            self.ws["A2"] = sous_titre
            self.ligne = 3
        self.ligne += 1
        self.largeurs: dict[int, int] = {}

    def titre(self, texte: str) -> None:
        self.ws.cell(self.ligne, 1, texte).font = SOUS_TITRE
        self.ligne += 1

    def texte(self, texte: str) -> None:
        self.ws.cell(self.ligne, 1, texte)
        self.ligne += 1

    def tableau(self, enregistrements: Sequence[Mapping[str, Any]], colonnes: Sequence[str] | None = None,
                formats: Mapping[str, str] | None = None) -> None:
        lignes = [_aplatir(r) for r in enregistrements]
        if not lignes:
            self.texte("(aucune donnée)")
            self.ligne += 1
            return
        if colonnes is None:
            colonnes = []
            for r in lignes:
                colonnes += [k for k in r if k not in colonnes]
        formats = formats or {}
        for j, c in enumerate(colonnes, start=1):
            cel = self.ws.cell(self.ligne, j, LIBELLES.get(c, c.replace("_", " ").capitalize()))
            cel.font, cel.fill = ENTETE, FOND_ENTETE
            cel.alignment = Alignment(wrap_text=True, vertical="center")
            self.largeurs[j] = max(self.largeurs.get(j, 10), min(len(c) + 2, 24))
        self.ligne += 1
        for r in lignes:
            for j, c in enumerate(colonnes, start=1):
                v = r.get(c)
                cel = self.ws.cell(self.ligne, j, _cellule(v))
                fmt = formats.get(c) or _format(c, v)
                if fmt:
                    cel.number_format = fmt
                if isinstance(v, str):
                    self.largeurs[j] = max(self.largeurs.get(j, 10), min(len(v) + 2, 60))
                    if len(v) > 60:
                        cel.alignment = Alignment(wrap_text=True, vertical="top")
            self.ligne += 1
        self.ligne += 1

    def fin(self) -> None:
        for j, w in self.largeurs.items():
            self.ws.column_dimensions[get_column_letter(j)].width = w


def _e(centimes: Any) -> float | None:
    return None if centimes is None else centimes / 100


def ecrire_rapport_equipe(chemin: Path, entreprise: str, periodes: Sequence[Mapping[str, Any]], nom_entreprise: str | None = None) -> None:
    """`periodes` : sorties d'équipe des périodes 0 à t (`ecrire_sorties_equipes`), dans l'ordre."""
    courant = periodes[-1]
    t = courant["periode"]
    rapport = courant["rapport"]
    classeur = Workbook()
    classeur.remove(classeur.active)

    # -- Synthèse -------------------------------------------------------------------------------
    s = _Feuille(classeur, "Synthèse", f"{nom_entreprise or entreprise} ({entreprise}) — rapport de fin de période {t}")
    moi = next((e for e in courant["actualites"]["entreprises"] if e["entreprise"] == entreprise), {})
    s.tableau([
        {"rubrique": "Budget de la période", "valeur": _e(rapport.get("budget_courant"))},
        {"rubrique": "Budget de la période suivante", "valeur": _e(rapport.get("budget_suivant"))},
        {"rubrique": "Chiffre d'affaires", "valeur": moi.get("chiffre_affaires")},
        {"rubrique": "Contribution nette", "valeur": moi.get("contribution_nette")},
        {"rubrique": "Indice de performance", "valeur": moi.get("indice")},
    ], ["rubrique", "valeur"], {"valeur": EUROS})
    s.ws.cell(s.ligne - 2, 2).number_format = DECIMAL  # indice
    v = rapport.get("validations") or {}
    if v:
        s.titre("Contrôle de vos décisions")
        s.texte("Décisions par défaut (reconduction) : " + ("oui" if v.get("decisions_par_defaut") else "non"))
        s.texte(f"Engagé demandé : {(_e(v.get('engagements_avant')) or 0):,.0f} € ; engagé retenu : "
                f"{(_e(v.get('engagements_apres')) or 0):,.0f} €".replace(",", " "))
        if v.get("ecretages"):
            s.texte("Prix modifiés par le contrôle :")
            s.tableau(v["ecretages"])
        if v.get("coupes"):
            s.texte("Coupes budgétaires :")
            s.tableau(v["coupes"])
        s.ligne += 1
    coach = courant.get("coach") or {}
    if coach.get("actif") and coach.get("affiches"):
        s.titre("Coach")
        s.tableau([{"gravite": m["gravite"], "message": m["texte"], "voir": m["lien"]} for m in coach["affiches"]])
    j = courant.get("journal")
    if j:
        s.titre("Journal : vos prévisions de la période")
        s.tableau(j["previsions"])
        s.texte(f"Erreur moyenne {j['mape']:.0%} ; biais {j['biais']:+.0%}"
                + ("" if j["couverture"] is None else f" ; couverture des intervalles {j['couverture']:.0%}"))
    s.fin()

    # -- Actualités : entreprises, marchés, environnement ------------------------------------------
    s = _Feuille(classeur, "Entreprises", "Actualités publiques : toutes les entreprises, chaque période")
    s.tableau([{"periode": p["periode"], **e} for p in periodes for e in p["actualites"]["entreprises"]],
              formats={"indice": DECIMAL})
    s.fin()
    s = _Feuille(classeur, "Marchés", "Actualités publiques : taille des marchés et marques, chaque période")
    s.titre("Taille des marchés")
    s.tableau([{"periode": p["periode"], "marche": k, "taille_sieges": m["taille_sieges"], "taille_valeur": m["taille_valeur"]}
               for p in periodes for k, m in p["actualites"]["marches"].items()], formats={"taille_sieges": ENTIER})
    s.titre("Marques")
    s.tableau([{"periode": p["periode"], "marche": k, **{c: b.get(c) for c in ("marque", "entreprise", "nom", "prix", "sieges",
               "part_volume", "part_valeur", "valeur", "nouvelle", "modifiee")}, **{f"x.{a}": x for a, x in b.get("attributs", {}).items()}}
               for p in periodes for k, m in p["actualites"]["marches"].items() for b in m["marques"]],
              formats={"sieges": ENTIER, "prix": PRIX})
    def _evenement(p: Mapping[str, Any], x: Any) -> dict[str, Any]:
        return {"periode": p["periode"], **(x if isinstance(x, Mapping) else {"marque": x})}

    lancements = [_evenement(p, x) for p in periodes for x in p["actualites"].get("lancements", [])]
    retraits = [_evenement(p, x) for p in periodes for x in p["actualites"].get("retraits", [])]
    if lancements:
        s.titre("Lancements")
        s.tableau(lancements)
    if retraits:
        s.titre("Retraits")
        s.tableau(retraits)
    s.fin()
    s = _Feuille(classeur, "Environnement", "Conjoncture, prix de calcul et événements annoncés")
    lignes = []
    for p in periodes:
        env = p["actualites"]["environnement"]
        lignes.append({"periode": p["periode"], **{k: v for k, v in env.items() if not isinstance(v, (list, Mapping))},
                       **{f"prix_calcul.{k}": v for k, v in (env.get("prix_calcul") or {}).items()},
                       **{f"prix_calcul_suivant.{k}": v for k, v in (env.get("prix_calcul_suivant") or {}).items()}})
    s.tableau(lignes, formats={"ipc": FIN, "ipc_suivant": FIN})
    env = courant["actualites"]["environnement"]
    s.titre("Événements annoncés")
    s.tableau(list(env.get("evenements") or []))
    if env.get("non_conformes"):
        s.titre("Marques non conformes à une réglementation")
        s.tableau([{"marque": k, "detail": v} for k, v in env["non_conformes"].items()])
    s.fin()

    # -- Comptes ------------------------------------------------------------------------------------
    s = _Feuille(classeur, "Comptes", "Comptes de résultat de votre entreprise (euros)")
    s.titre("Par marque")
    s.tableau([{"periode": p["periode"], "marque": b, **{r: _e(c.get(r)) for r in RUBRIQUES}}
               for p in periodes for b, c in (p["rapport"].get("comptes") or {}).get("par_marque", {}).items()],
              formats={r: EUROS for r in RUBRIQUES})
    s.titre("Par marché")
    s.tableau([{"periode": p["periode"], "marche": k, **{r: _e(c.get(r)) for r in RUBRIQUES}}
               for p in periodes for k, c in (p["rapport"].get("comptes") or {}).get("par_marche", {}).items()],
              formats={r: EUROS for r in RUBRIQUES})
    s.titre("Division")
    s.tableau([{"periode": p["periode"], **{r: _e((p["rapport"].get("comptes") or {}).get("division", {}).get(r)) for r in RUBRIQUES_DIVISION}}
               for p in periodes if (p["rapport"].get("comptes") or {}).get("division")], formats={r: EUROS for r in RUBRIQUES_DIVISION})
    if rapport.get("prets"):
        s.titre("Prêts")
        s.tableau(list(rapport["prets"]))
    s.fin()

    # -- Opérations : canaux, force commerciale, capacité ----------------------------------------------
    s = _Feuille(classeur, "Opérations", "Ventes par canal, prix nets, force commerciale et capacité, par marque")
    lignes = []
    for p in periodes:
        r = p["rapport"]
        cap = r.get("capacite") or {}
        fc = r.get("force_commerciale") or {}
        for b in sorted(r.get("ventes_canal") or {}):
            lignes.append({
                "periode": p["periode"], "marque": b,
                **{f"ventes.{c}": x for c, x in r["ventes_canal"][b].items()},
                "ventes_perdues": (r.get("ventes_perdues") or {}).get(b),
                **{f"prix_net.{c}": x for c, x in (fc.get("prix_nets") or {}).get(b, {}).items()},
                **{f"etp.{c}": x for c, x in (fc.get("effectifs") or {}).get(b, {}).items()},
                "plan_capacite": (cap.get("plafond") or {}).get(b),
                "sieges_servis": (cap.get("sieges_servis") or {}).get(b),
                "cout_unitaire": (cap.get("cout_unitaire") or {}).get(b),
                "cout_unitaire_estime": (cap.get("cout_unitaire_estime") or {}).get(b),
                "cumul_experience": (cap.get("cumul") or {}).get(b),
            })
    s.tableau(lignes, formats={c: ENTIER for c in ("ventes_perdues", "plan_capacite", "sieges_servis", "cumul_experience")}
              | {c: PRIX for c in ("cout_unitaire", "cout_unitaire_estime")})
    s.titre("Parc GPU")
    s.tableau([{"periode": p["periode"], "utilisation": u} for p in periodes
               for u in ((p["rapport"].get("capacite") or {}).get("utilisation_parc") or {}).values()])
    s.fin()

    # -- R&D ---------------------------------------------------------------------------------------
    s = _Feuille(classeur, "R&D", f"Projets à la fin de la période {t}")
    s.tableau([{**{k: x for k, x in pr.items() if k not in ("attributs", "depense", "entreprise")}, "depense": _e(pr.get("depense")),
                **{f"x.{a}": x for a, x in pr.get("attributs", {}).items()}} for pr in rapport.get("projets", [])],
              formats={"depense": EUROS})
    for cle, titre in (("faisabilites", "Études de faisabilité"), ("estimations", "Estimations du budget restant")):
        valeurs = rapport.get(cle) or {}
        if valeurs:
            s.titre(titre)
            s.tableau([{"projet": k, **(x if isinstance(x, Mapping) else {"valeur": x})} for k, x in valeurs.items()])
    s.fin()

    # -- Études livrées -------------------------------------------------------------------------------
    s = _Feuille(classeur, "Études", f"Études livrées en fin de période {t} (estimations sur échantillon : voir les intervalles)")
    if not courant["etudes"]:
        s.texte("Aucune étude commandée pour cette période.")
    for et in courant["etudes"]:
        s.titre(f"{et['type']} — {et['nom']} — {et['marche']}" + (" (échantillon renforcé)" if et.get("renforce") else "")
                + (f" — n = {et['n']}" if et.get("n") else ""))
        if et.get("sans_objet"):
            s.texte("Sans objet sur ce marché pour cette période.")
            continue
        for nom, enregistrements in (et.get("tableaux") or {}).items():
            s.texte(nom.replace("_", " "))
            if isinstance(enregistrements, Mapping):
                enregistrements = [{"cle": k, **(x if isinstance(x, Mapping) else {"valeur": x})} for k, x in enregistrements.items()]
            s.tableau(list(enregistrements))
    s.fin()

    # -- Décomposition et écarts -------------------------------------------------------------------------
    s = _Feuille(classeur, "Décomposition", "Variation de chaque indicateur : dynamique héritée, vos décisions, concurrents, environnement")
    lignes = []
    for p in periodes:
        d = p.get("decomposition") or {}
        for cle, x in (d.get("indicateurs") or {}).items():
            objet, nature = cle.split(":")
            lignes.append({"periode": p["periode"], "objet": objet, "indicateur": nature,
                           **{k: x.get(k) for k in ("avant", "herite", "decisions", "concurrents", "environnement", "apres")}})
    s.tableau(lignes, formats={k: DECIMAL for k in ("avant", "herite", "decisions", "concurrents", "environnement", "apres")})
    ec = courant.get("ecarts")
    if ec:
        s.titre(f"Analyse des écarts de contribution après marketing (période {t})")
        s.tableau([{"marque": b, "variation": x["variation"], **{f"effet.{k}": e for k, e in x["effets"].items()}}
                   for b, x in ec.get("par_marque", {}).items()], formats={"variation": EUROS})
    s.fin()

    mise_en_page(classeur)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    classeur.save(chemin)
