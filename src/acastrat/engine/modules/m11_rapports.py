"""M11 — Rapports, décomposition causale, analyse des écarts, coach et journal (`M11-coach-et-rapports.md`).

M11 lit l'historique de la partie et n'écrit rien dans l'état (étape 13, sans effet dans le pipeline).
- `actualites` : actualités du marché (publiques) ;
- `rapport_entreprise` : rapport privé, extrait de la vue privée construite par étiquettes ;
- `decomposition` : partage de Shapley de la variation d'un indicateur entre dynamique héritée, décisions
  de l'entreprise, concurrents et environnement, par rejeu contrefactuel ; `detail_par_levier` : valeur
  d'Owen des 5 leviers (console) ;
- `analyse_des_ecarts` : effets marché, part, prix, mix canal, coût unitaire et marketing (exacte) ;
- `coach` : système de règles déterministe qui ne lit que la vue d'équipe 𝓘_{f,t} ;
- `evaluer_journal` : précision, biais, couverture et score d'intervalle des prévisions.
"""

from __future__ import annotations

import copy
import itertools
import math
from collections.abc import Mapping, Sequence
from typing import Any

from ..decisions.schema import _degeler
from ..etat.visibilite import EXACT_DECLARE
from ..rejeu import decisions_reconduites, decisions_reelles, rejouer
from ..vues import VueEquipe, vue_privee, vue_publique
from . import m09_etudes as m09


# ----------------------------------------------------------------------------------------
# Indicateurs
# ----------------------------------------------------------------------------------------
def _prix(etat: Any) -> dict[str, float]:
    return {b: m["prix"] for d in etat.decisions_appliquees.values() for b, m in d.formulaires["mix"].items()}


def ventes_valeur_marque(registre: Any, etat: Any) -> dict[str, float]:
    """Ventes au prix client p (1 − δ_c), en euros, par marque active."""
    remises = {c: d["remise"] for c, d in registre.groupe("m04.canaux").items()}
    prix = _prix(etat)
    vc = etat.sous_etat("marche").ventes_canal
    return {b: sum(q * prix[b] * (1.0 - remises[c]) for c, q in vc.get(b, {}).items())
            for b in vc if b in prix}


def actualites(h: m09.Historique, periode: int) -> dict[str, Any]:
    """Actualités du marché (§4.1), publiques : environnement, marchés et marques, entreprises."""
    etat = h.etats[periode]
    env = etat.sous_etat("env")
    port = etat.sous_etat("portefeuille")
    vc = etat.sous_etat("marche").ventes_canal
    valeur = ventes_valeur_marque(h.registre, etat)
    prix = _prix(etat)
    marches = {}
    for marche in sorted(h.registre.monde["marches"]):
        actives = [m for m in port.actives() if m.marche == marche]
        sieges = {m.id: sum(vc.get(m.id, {}).values()) for m in actives}
        tot_s, tot_v = sum(sieges.values()), sum(valeur.get(m.id, 0.0) for m in actives)
        marches[marche] = {
            "taille_sieges": tot_s,
            "taille_valeur": tot_v,
            "marques": [
                {
                    "marque": m.id, "nom": m.nom, "entreprise": m.entreprise, "prix": prix.get(m.id),
                    "attributs": dict(m.attributs), "sieges": sieges[m.id], "valeur": valeur.get(m.id, 0.0),
                    "part_volume": sieges[m.id] / tot_s if tot_s else 0.0,
                    "part_valeur": valeur.get(m.id, 0.0) / tot_v if tot_v else 0.0,
                    "nouvelle": m.periode_lancement == periode and periode > 0,
                    "modifiee": m.periode_modification == periode,
                }
                for m in sorted(actives, key=lambda m: m.id)
            ],
        }
    fin = etat.sous_etat("finance")
    return {
        "periode": periode,
        "environnement": {
            "inflation": env.inflation, "ipc": env.ipc, "ipc_suivant": env.ipc_suivant,
            "croissance_pib": env.croissance_pib, "prix_calcul": dict(env.prix_calcul),
            "prix_calcul_suivant": dict(env.prix_calcul_suivant),
            "croissance_pib_suivante": env.croissance_pib_suivante,
            # événements annoncés jusqu'à cette période (M10 §4.6), en vigueur ou à venir
            "evenements": [_degeler(e) for e in env.evenements],
            # réglementations annoncées : marques actives sous le seuil (M06 §4.7)
            "non_conformes": {r: list(m) for r, m in port.non_conformes.items()},
        },
        "marches": marches,
        "entreprises": [
            {"entreprise": f, "chiffre_affaires": fin.chiffre_affaires[f] / 100.0,
             "contribution_nette": fin.contribution_nette[f] / 100.0, "indice": fin.indice.get(f),
             "composantes": dict(fin.composantes_indice.get(f, {}))}
            for f in sorted(fin.chiffre_affaires)
        ],
        "lancements": [m.id for m in port.marques if m.periode_lancement == periode and periode > 0],
        "retraits": [m.id for m in port.marques if m.periode_retrait == periode],
    }


def rapport_entreprise(h: m09.Historique, entreprise: str, periode: int) -> dict[str, Any]:
    """Rapport privé (§4.1), extrait de la vue privée de l'entreprise (étiquettes de visibilité)."""
    v = vue_privee(h.etats[periode], entreprise)
    se = v["sous_etats"]
    fin, cap, port = se.get("finance", {}), se.get("capacite", {}), se.get("portefeuille", {})
    return {
        "periode": periode,
        "comptes": fin.get("comptes", {}).get(entreprise),
        "budget_courant": fin.get("budget_courant", {}).get(entreprise),
        "budget_suivant": fin.get("budget_suivant", {}).get(entreprise),
        "prets": fin.get("prets", []),
        "ventes_canal": se.get("marche", {}).get("ventes_canal", {}),
        "ventes_perdues": se.get("marche", {}).get("ventes_perdues", {}),
        "capacite": cap,
        "projets": port.get("projets", []),
        "faisabilites": port.get("faisabilites", {}),
        "estimations": port.get("estimations", {}).get(entreprise, {}),
        "force_commerciale": se.get("distribution", {}),
        "decisions": v["decisions_appliquees"].get(entreprise),
        "validations": v["validations"].get(entreprise),
    }


# ----------------------------------------------------------------------------------------
# §4.2 Décomposition causale par rejeu contrefactuel
# ----------------------------------------------------------------------------------------
GROUPES = ("D", "C", "E")
LEVIERS = ("prix", "communication", "distribution", "produit", "capacite")
TOUS = frozenset(LEVIERS)


def decisions_hybrides(ref: Mapping[str, Any], reel: Mapping[str, Any], leviers: frozenset[str]) -> dict[str, Any]:
    """Jeu de décisions dont les leviers listés sont réels et les autres reconduits (valeur de référence).

    Leviers : prix ; communication (publicité, objectifs perceptuels, initiatives, études) ; distribution
    (effectifs, budgets digitaux) ; produit (portefeuille, R&D) ; capacité (plan, achat de parc, priorités).
    Une marque qui n'existe que d'un côté prend toutes ses valeurs de ce côté."""
    if leviers == TOUS:
        return copy.deepcopy(dict(reel))
    if not leviers:
        return copy.deepcopy(dict(ref))
    cote_produit = reel if "produit" in leviers else ref
    marques = sorted(cote_produit["mix"])
    d: dict[str, Any] = {"entreprise": reel["entreprise"]}
    for cle in ("portefeuille", "rd", "estimations_immediates"):
        d[cle] = copy.deepcopy(cote_produit.get(cle, []))
    d["mix"], d["force_commerciale"] = {}, {}
    for b in marques:
        base = ref if b in ref["mix"] else reel
        mix = copy.deepcopy(base["mix"][b])
        if b in reel["mix"]:
            if "prix" in leviers:
                mix["prix"] = reel["mix"][b]["prix"]
            if "communication" in leviers:
                mix["pub"] = copy.deepcopy(reel["mix"][b]["pub"])
                mix["objectifs_perceptuels"] = copy.deepcopy(reel["mix"][b]["objectifs_perceptuels"])
            if "capacite" in leviers:
                mix["plan_capacite"] = reel["mix"][b]["plan_capacite"]
        d["mix"][b] = mix
        cote_fc = reel if ("distribution" in leviers and b in reel["force_commerciale"]) else base
        d["force_commerciale"][b] = copy.deepcopy(cote_fc["force_commerciale"][b])
    cote_com = reel if "communication" in leviers else ref
    d["initiatives"] = [copy.deepcopy(i) for i in cote_com.get("initiatives", []) if i["marque"] in d["mix"]]
    d["etudes"] = copy.deepcopy(cote_com.get("etudes", []))
    cap = copy.deepcopy((reel if "capacite" in leviers else ref).get("capacite", {"achat_parc_uc": 0.0, "priorite": []}))
    cap["priorite"] = [b for b in cap.get("priorite", []) if b in d["mix"]]
    d["capacite"] = cap
    return d


class Rejeux:
    """Rejeux contrefactuels d'une période, mis en cache (nombres aléatoires communs, aucune persistance)."""

    def __init__(self, h: m09.Historique, periode: int):
        if periode < 1:
            raise ValueError("la décomposition commence à la période 1")
        self.h, self.periode = h, periode
        self.precedent, self.etat = h.etats[periode - 1], h.etats[periode]
        self.reel = decisions_reelles(self.etat)
        self.ref = decisions_reconduites(self.precedent, h.registre.valeur("m03.part_recherche_max"))
        self.entreprises = sorted(self.reel)
        self._cache: dict[Any, Any] = {}
        self.nombre = 0

    def etat_pour(self, leviers: Mapping[str, frozenset[str]], env_reel: bool) -> Any:
        """État de la période avec, pour chaque entreprise, l'ensemble de ses leviers réels."""
        cle = (tuple((f, tuple(sorted(leviers.get(f, frozenset())))) for f in self.entreprises), env_reel)
        if cle not in self._cache:
            if env_reel and all(leviers.get(f, frozenset()) == TOUS for f in self.entreprises):
                self._cache[cle] = self.etat
            else:
                soumises = {f: decisions_hybrides(self.ref[f], self.reel[f], leviers.get(f, frozenset())) for f in self.entreprises}
                self._cache[cle] = rejouer(self.precedent, soumises, self.h.scenario, self.h.registre, self.h.graines,
                                           self.h.actions_console.get(self.periode, ()), env_fige=not env_reel)
                self.nombre += 1
        return self._cache[cle]

    def coalition(self, entreprise: str, groupes: frozenset[str], leviers_d: frozenset[str] = TOUS) -> Any:
        leviers = {f: (leviers_d if "D" in groupes else frozenset()) if f == entreprise
                   else (TOUS if "C" in groupes else frozenset()) for f in self.entreprises}
        return self.etat_pour(leviers, "E" in groupes)


def marques_de(h: m09.Historique, entreprise: str, periodes: Sequence[int]) -> list[str]:
    ids = set()
    for p in periodes:
        ids |= {m.id for m in h.etats[p].sous_etat("portefeuille").actives(entreprise)}
    return sorted(ids)


def indicateurs(registre: Any, etat: Any, entreprise: str, marques: Sequence[str]) -> dict[str, float | None]:
    """Indicateurs décomposés (§4.2) : ventes en sièges, part de marché en valeur (points), contribution après
    marketing (€) par marque ; contribution nette de la division (€). None : non défini (période 0).
    Une marque absente de l'état (lancée dans la période, rejouée sans les décisions qui la lancent) vaut 0 :
    ni ventes, ni part, ni contribution (journal D29)."""
    vc = etat.sous_etat("marche").ventes_canal
    valeur = ventes_valeur_marque(registre, etat)
    port = etat.sous_etat("portefeuille")
    compte = etat.sous_etat("finance").comptes.get(entreprise)
    sortie: dict[str, float | None] = {}
    for b in marques:
        m = port.marque(b)
        du_marche = [x.id for x in port.actives() if m is not None and x.marche == m.marche]
        tot = sum(valeur.get(x, 0.0) for x in du_marche)
        sortie[f"{b}:sieges"] = sum(vc.get(b, {}).values())
        sortie[f"{b}:part_valeur"] = 100.0 * valeur.get(b, 0.0) / tot if tot else 0.0
        if compte is None:
            sortie[f"{b}:contribution_apres_marketing"] = None
        else:
            sortie[f"{b}:contribution_apres_marketing"] = compte.par_marque.get(b, {}).get("contribution_apres_marketing", 0) / 100.0
    cn = etat.sous_etat("finance").contribution_nette.get(entreprise)
    sortie["division:contribution_nette"] = cn / 100.0 if compte is not None else None
    return sortie


def poids_shapley(taille: int, joueurs: int) -> float:
    return math.factorial(taille) * math.factorial(joueurs - taille - 1) / math.factorial(joueurs)


def _parties(elements: Sequence[str]) -> list[frozenset[str]]:
    return [frozenset(c) for r in range(len(elements) + 1) for c in itertools.combinations(elements, r)]


def decomposition(h: m09.Historique, entreprise: str, periode: int, rejeux: Rejeux | None = None) -> dict[str, Any]:
    """Valeurs exactes (console) : pour chaque indicateur, Y_{t−1}, Y_t, H et φ_D, φ_C, φ_E."""
    r = rejeux or Rejeux(h, periode)
    marques = marques_de(h, entreprise, [periode - 1, periode])
    v = {s: indicateurs(h.registre, r.coalition(entreprise, s), entreprise, marques) for s in _parties(GROUPES)}
    avant = indicateurs(h.registre, h.etats[periode - 1], entreprise, marques)
    sortie = {}
    for cle, y in v[frozenset(GROUPES)].items():
        y0 = v[frozenset()][cle]
        if y is None or y0 is None:
            continue
        phi = {}
        for g in GROUPES:
            autres = [x for x in GROUPES if x != g]
            phi[g] = sum(poids_shapley(len(s), 3) * (v[s | {g}][cle] - v[s][cle]) for s in _parties(autres))
        precedent = avant.get(cle)
        sortie[cle] = {
            "avant": precedent, "apres": y, "reference": y0,
            "herite": None if precedent is None else y0 - precedent,
            "decisions": phi["D"], "concurrents": phi["C"], "environnement": phi["E"],
        }
    return {"entreprise": entreprise, "periode": periode, "indicateurs": sortie}


def detail_par_levier(h: m09.Historique, entreprise: str, periode: int, rejeux: Rejeux | None = None,
                      indicateur: str | None = None) -> dict[str, dict[str, float]]:
    """Valeur d'Owen des 5 leviers de l'entreprise (unions a priori : {leviers}, {C}, {E}) ; console.

    La somme des leviers vaut φ_D. Coût : 4 × 32 rejeux (moins le cache)."""
    r = rejeux or Rejeux(h, periode)
    marques = marques_de(h, entreprise, [periode - 1, periode])
    valeurs: dict[tuple[frozenset[str], frozenset[str]], dict[str, float | None]] = {}

    def v(groupes: frozenset[str], leviers: frozenset[str]) -> dict[str, float | None]:
        cle = (groupes, leviers)
        if cle not in valeurs:
            g = groupes | ({"D"} if leviers else set())
            valeurs[cle] = indicateurs(h.registre, r.coalition(entreprise, frozenset(g), leviers), entreprise, marques)
        return valeurs[cle]

    sortie: dict[str, dict[str, float]] = {}
    cles = [indicateur] if indicateur else [k for k, y in v(frozenset({"C", "E"}), TOUS).items() if y is not None]
    for lev in LEVIERS:
        autres = [x for x in LEVIERS if x != lev]
        for cle in cles:
            total = 0.0
            for rr in _parties(["C", "E"]):
                w_r = poids_shapley(len(rr), 3)
                for tt in _parties(autres):
                    w_t = poids_shapley(len(tt), len(LEVIERS))
                    total += w_r * w_t * (v(rr, tt | {lev})[cle] - v(rr, tt)[cle])
            sortie.setdefault(cle, {})[lev] = total
    return sortie


def barres_equipe(registre: Any, d: Mapping[str, Any]) -> dict[str, Any]:
    """Les 4 barres agrégées (champs déclarés exacts), arrondies : 0,1 point de part, 1 % des ventes de t−1,
    1 000 € de contribution."""
    pas_part = float(registre.valeur("m11.arrondi_part"))
    pas_ventes = float(registre.valeur("m11.arrondi_ventes"))

    def arrondi(x: float | None, pas: float) -> float | None:
        return None if x is None else round(x / pas) * pas if pas > 0 else x

    sortie = {}
    for cle, val in d["indicateurs"].items():
        if cle.endswith(":part_valeur"):
            pas = pas_part
        elif cle.endswith(":sieges"):
            pas = max(1.0, pas_ventes * (val["avant"] or 0.0))
        else:
            pas = 1000.0
        sortie[cle] = {k: arrondi(val[k], pas) for k in ("avant", "herite", "decisions", "concurrents", "environnement", "apres")}
    return {"visibilite": EXACT_DECLARE, "periode": d["periode"], "indicateurs": sortie}


# ----------------------------------------------------------------------------------------
# §4.3 Analyse comptable des écarts
# ----------------------------------------------------------------------------------------
def _donnees_marque(h: m09.Historique, etat: Any, entreprise: str, b: str) -> dict[str, Any] | None:
    port = etat.sous_etat("portefeuille")
    compte = etat.sous_etat("finance").comptes.get(entreprise)
    m = port.marque(b)
    if compte is None or m is None or b not in compte.par_marque:
        return None
    vc = etat.sous_etat("marche").ventes_canal
    q_c = dict(vc.get(b, {}))
    q = sum(q_c.values())
    lignes = compte.par_marque[b]
    taille = sum(sum(vc.get(x.id, {}).values()) for x in port.actives() if x.marche == m.marche)
    return {
        "Q": q, "w": {c: v / q for c, v in q_c.items()} if q else {}, "pn": dict(etat.sous_etat("distribution").prix_nets.get(b, {})),
        "ca": lignes["chiffre_affaires"] / 100.0, "cs": lignes["cout_service"] / 100.0, "mk": lignes["marketing"] / 100.0,
        "capm": lignes["contribution_apres_marketing"] / 100.0, "M": taille,
    }


def analyse_des_ecarts(h: m09.Historique, entreprise: str, periode: int) -> dict[str, Any] | None:
    """ΔCApM par marque en effets marché, part, prix, mix canal, coût unitaire et marketing (identité exacte),
    puis écarts de la division jusqu'à ΔCN. None en période 1 (pas de compte en période 0)."""
    avant_e, apres_e = h.etats[periode - 1], h.etats[periode]
    if entreprise not in avant_e.sous_etat("finance").comptes:
        return None
    marques = marques_de(h, entreprise, [periode - 1, periode])
    par_marque = {}
    for b in marques:
        a, n = _donnees_marque(h, avant_e, entreprise, b), _donnees_marque(h, apres_e, entreprise, b)
        if a is None and n is None:
            continue
        if a is None or a["Q"] == 0:
            effets = {"lancement": n["capm"] - (a["capm"] if a else 0.0)}
        elif n is None:
            effets = {"retrait": -a["capm"]}
        else:
            pbar_a, pbar_n = a["ca"] / a["Q"], (n["ca"] / n["Q"] if n["Q"] else 0.0)
            cbar_a, cbar_n = a["cs"] / a["Q"], (n["cs"] / n["Q"] if n["Q"] else 0.0)
            marge = pbar_a - cbar_a
            s_a = a["Q"] / a["M"] if a["M"] else 0.0
            s_n = n["Q"] / n["M"] if n["M"] else 0.0
            mix = n["Q"] * sum((n["w"].get(c, 0.0) - a["w"].get(c, 0.0)) * a["pn"].get(c, 0.0) for c in set(n["w"]) | set(a["w"]))
            effets = {
                "marche": (n["M"] - a["M"]) * s_a * marge,
                "part": n["M"] * (s_n - s_a) * marge,
                "prix": n["Q"] * (pbar_n - pbar_a) - mix,
                "mix_canal": mix,
                "cout_unitaire": -n["Q"] * (cbar_n - cbar_a),
                "marketing": -(n["mk"] - a["mk"]),
            }
        par_marque[b] = {"variation": (n["capm"] if n else 0.0) - (a["capm"] if a else 0.0), "effets": effets}
    div_a = avant_e.sous_etat("finance").comptes[entreprise].division
    div_n = apres_e.sous_etat("finance").comptes[entreprise].division
    autres = {k: -(div_n.get(k, 0) - div_a.get(k, 0)) / 100.0 for k in
              ("recrutement_licenciement", "etudes", "rd", "capacite_inutilisee", "interets", "exceptionnels")}
    return {
        "periode": periode,
        "par_marque": par_marque,
        "division": {"variation_contribution_nette": (div_n["contribution_nette"] - div_a["contribution_nette"]) / 100.0,
                     "effets_marques": sum(m["variation"] for m in par_marque.values()), "autres_lignes": autres},
    }


# ----------------------------------------------------------------------------------------
# §4.5 Journal : qualité des prévisions
# ----------------------------------------------------------------------------------------
def score_intervalle(bas: float, haut: float, y: float, alpha: float) -> float:
    """Score d'intervalle de Gneiting & Raftery (2007), non normalisé."""
    s = haut - bas
    if y < bas:
        s += 2.0 / alpha * (bas - y)
    if y > haut:
        s += 2.0 / alpha * (y - haut)
    return s


def valeur_realisee(vue: VueEquipe, periode: int, indicateur: str, marque: str | None) -> float | None:
    """Valeur réalisée d'un indicateur du journal, lue dans la vue de l'équipe."""
    act = vue.actualites[periode]
    if indicateur == "contribution_nette":
        return next((e["contribution_nette"] for e in act["entreprises"] if e["entreprise"] == vue.entreprise), None)
    for marche in act["marches"].values():
        for m in marche["marques"]:
            if m["marque"] == marque:
                return {"ventes": m["sieges"], "part_valeur": m["part_valeur"], "part_volume": m["part_volume"]}.get(indicateur)
    return None


def evaluer_journal(vue: VueEquipe, periode: int, alpha: float) -> dict[str, Any] | None:
    """Comparaison prévu / réalisé des prévisions du journal de la période (§4.5)."""
    entree = vue.journal.get(periode)
    if not entree:
        return None
    lignes = []
    for p in entree.get("previsions", []):
        y = valeur_realisee(vue, periode, p["indicateur"], p.get("marque"))
        if y is None or y == 0:
            continue
        ligne = {**p, "realise": y, "erreur_relative": (p["valeur"] - y) / y}
        if p.get("intervalle"):
            bas, haut = p["intervalle"]
            ligne["dans_intervalle"] = bas <= y <= haut
            ligne["score_intervalle"] = score_intervalle(bas, haut, y, alpha) / abs(y)
        lignes.append(ligne)
    if not lignes:
        return None
    erreurs = [l["erreur_relative"] for l in lignes]
    avec_ic = [l for l in lignes if "dans_intervalle" in l]
    return {
        "periode": periode, "previsions": lignes,
        "mape": sum(abs(e) for e in erreurs) / len(erreurs),
        "biais": sum(erreurs) / len(erreurs),
        "couverture": sum(l["dans_intervalle"] for l in avec_ic) / len(avec_ic) if avec_ic else None,
        "score_intervalle": sum(l["score_intervalle"] for l in avec_ic) / len(avec_ic) if avec_ic else None,
    }


# ----------------------------------------------------------------------------------------
# Vue d'équipe 𝓘_{f,t}
# ----------------------------------------------------------------------------------------
def vue_equipe(h: m09.Historique, entreprise: str, periode: int, journal: Mapping[int, Any] | None = None,
               decompositions: Mapping[int, Any] | None = None) -> VueEquipe:
    """Ensemble d'information de l'entreprise jusqu'à la période t. `decompositions` : période -> résultat de
    `decomposition` (calculé à part, coûteux) ; seules les 4 barres arrondies entrent dans la vue."""
    decompositions = decompositions or {}
    return VueEquipe(
        entreprise=entreprise,
        periode=periode,
        publique=tuple(vue_publique(h.etats[p]) for p in range(periode + 1)),
        privee=tuple(vue_privee(h.etats[p], entreprise) for p in range(periode + 1)),
        actualites=tuple(actualites(h, p) for p in range(periode + 1)),
        rapports=tuple(rapport_entreprise(h, entreprise, p) for p in range(periode + 1)),
        etudes=tuple(tuple(m09.etudes_livrees(h, entreprise, p)) for p in range(periode + 1)),
        decompositions=tuple(barres_equipe(h.registre, decompositions[p]) if p in decompositions else None
                             for p in range(periode + 1)),
        journal=dict(journal or {}),
    )


def vues_equipe(h: m09.Historique, entreprise: str, journal: Mapping[int, Any] | None = None,
                decompositions: Mapping[int, Any] | None = None) -> list[VueEquipe]:
    """Vues 𝓘_{f,0}, …, 𝓘_{f,T} de toute la partie, chaque composant n'étant calculé qu'une fois."""
    decompositions = decompositions or {}
    periodes = range(len(h.etats))
    pub = [vue_publique(h.etats[p]) for p in periodes]
    priv = [vue_privee(h.etats[p], entreprise) for p in periodes]
    act = [actualites(h, p) for p in periodes]
    rap = [rapport_entreprise(h, entreprise, p) for p in periodes]
    etu = [tuple(m09.etudes_livrees(h, entreprise, p)) for p in periodes]
    dec = [barres_equipe(h.registre, decompositions[p]) if p in decompositions else None for p in periodes]
    return [
        VueEquipe(entreprise, t, tuple(pub[: t + 1]), tuple(priv[: t + 1]), tuple(act[: t + 1]), tuple(rap[: t + 1]),
                  tuple(etu[: t + 1]), tuple(dec[: t + 1]), {k: v for k, v in (journal or {}).items() if k <= t})
        for t in periodes
    ]


# ----------------------------------------------------------------------------------------
# §4.4 Coach automatique (règles déterministes, lecture de 𝓘_{f,t} seulement)
# ----------------------------------------------------------------------------------------
GRAVITES = {"alerte": 0, "attention": 1, "information": 2}


def coach_actif(registre: Any, profil: str, periode: int) -> bool:
    activation = registre.valeur("m11.coach_activation")
    if profil not in activation:
        raise ValueError(f"profil inconnu : {profil!r} ({', '.join(sorted(activation))})")
    reglage = activation[profil]
    if reglage == "actif":
        return True
    if reglage == "masque":
        return False
    return periode < 3  # « masqué à partir du tour 3 »


def _message(ident: str, gravite: str, objectif: str, texte: str, lien: str, enjeu: float = 0.0) -> dict[str, Any]:
    return {"id": ident, "gravite": gravite, "objectif": objectif, "texte": texte, "lien": lien, "enjeu": float(enjeu)}


def _euros(x: float) -> str:
    return f"{x:,.0f} €".replace(",", " ")


def _regles(vue: VueEquipe, registre: Any) -> list[dict[str, Any]]:
    seuils = registre.valeur("m11.coach_seuils")
    t = vue.periode
    rap = vue.rapports[t]
    act = vue.actualites[t]
    noms = {m["marque"]: m["nom"] for marche in act["marches"].values() for m in marche["marques"]}
    mes_marques = sorted(b for b in rap["ventes_canal"] if b in noms)
    messages = []

    # CO-RUPT : ventes perdues faute de capacité.
    for b in mes_marques:
        vendus = sum(rap["ventes_canal"][b].values())
        perdus = rap["ventes_perdues"].get(b, 0.0)
        if vendus > 0 and perdus > seuils["rupture"] * vendus:
            prix = next((m["prix"] for mm in act["marches"].values() for m in mm["marques"] if m["marque"] == b), 0.0) or 0.0
            messages.append(_message("CO-RUPT", "alerte", "D1",
                                     f"Vous avez refusé environ {perdus:,.0f} clients de {noms[b]} faute de capacité. Ils sont partis "
                                     "chez la concurrence et ne seront pas fidèles l'an prochain.".replace(",", " "),
                                     "rapport d'entreprise : capacité", perdus * prix))

    # CO-SURCAP : parc sous-utilisé.
    util = rap["capacite"].get("utilisation_parc", {}).get(vue.entreprise)
    inutilise = sum(rap["capacite"].get("inutilise", {}).get(vue.entreprise, {}).values()) / 100.0
    if util is not None and util < 1.0 - seuils["surcapacite"]:
        messages.append(_message("CO-SURCAP", "attention", "D1, D2",
                                 f"Votre parc n'a été utilisé qu'à {util:.0%}. Une partie de votre capacité a été payée sans servir. "
                                 "Quelle hypothèse de ventes aviez-vous retenue ?", "rapport d'entreprise : capacité", inutilise))

    # CO-BUDGET : coupes automatiques ou budget non dépensé.
    val = rap["validations"] or {}
    if val.get("coupes"):
        postes = ", ".join(sorted({c.get("categorie", "?") for c in val["coupes"]}))
        messages.append(_message("CO-BUDGET", "alerte", "E1",
                                 f"Vos engagements dépassaient le budget : des postes ont été coupés automatiquement ({postes}).",
                                 "rapport d'entreprise : décisions appliquées",
                                 (val.get("engagements_avant", 0) - val.get("engagements_apres", 0)) / 100.0))
    elif val.get("budget") and val["budget"] - val.get("engagements_apres", 0) > seuils["budget_non_depense"] * val["budget"]:
        reste = (val["budget"] - val["engagements_apres"]) / 100.0
        messages.append(_message("CO-BUDGET", "information", "E1",
                                 f"Vous n'avez pas engagé {_euros(reste)} de votre budget : ce montant est perdu.",
                                 "rapport d'entreprise : budget", reste))

    # CO-PRIX : prix écrêté ou relevé.
    for e in val.get("ecretages", []):
        b = e.get("marque")
        messages.append(_message("CO-PRIX", "attention", "C1",
                                 f"Votre décision de prix pour {noms.get(b, b)} n'a pas été appliquée telle quelle.",
                                 "rapport d'entreprise : décisions appliquées"))

    # CO-GPU : nouvelle génération annoncée et achat de parc décidé.
    env = act["environnement"]
    parc, parc_suivant = env["prix_calcul"].get("parc"), env["prix_calcul_suivant"].get("parc")
    achat = ((rap["decisions"] or {}).get("capacite") or {}).get("achat_parc_uc", 0.0)
    if parc and parc_suivant and parc_suivant < 0.8 * parc and achat > 0:
        messages.append(_message("CO-GPU", "attention", "D2",
                                 "Une nouvelle génération de GPU est annoncée : le parc acheté maintenant sera d'ancienne génération dans un an.",
                                 "actualités : environnement"))

    # CO-REG : réglementation annoncée, pas encore en vigueur, et marque de l'équipe sous le seuil.
    miennes = {m["marque"]: m for marche in act["marches"].values() for m in marche["marques"]
               if m["entreprise"] == vue.entreprise}
    for e in env.get("evenements", []):
        if e["code"] != "EV-REG" or e["periode_effet"] <= t:
            continue
        for b in env["non_conformes"].get(e["id"], []):
            if b in miennes:
                delai = e["periode_effet"] - t
                nom_attr = registre.monde["marches"][e["marche"]]["attributs"][e["attribut"]]["nom"]
                messages.append(_message(
                    "CO-REG", "alerte" if delai <= 1 else "attention", "F1",
                    f"La réglementation entre en vigueur au tour {e['periode_effet']} ({nom_attr} ≥ {e['seuil']:g} "
                    f"sur {e['marche'].capitalize()}). La marque {miennes[b]['nom']} n'est pas conforme. "
                    "Un projet R&D peut-il aboutir à temps ?",
                    "actualités : environnement ; R&D", miennes[b]["valeur"]))

    # CO-PERTE : contribution après marketing négative deux périodes de suite.
    n = int(seuils["periodes_perte"])
    for b in mes_marques:
        historique = []
        for p in range(max(1, t - n + 1), t + 1):
            comptes = vue.rapports[p]["comptes"]
            if comptes and b in comptes["par_marque"]:
                historique.append(comptes["par_marque"][b]["contribution_apres_marketing"])
        if len(historique) >= n and all(x < 0 for x in historique):
            messages.append(_message("CO-PERTE", "alerte", "B4",
                                     f"La marque {noms[b]} détruit de la valeur depuis {n} périodes. Repositionner, relancer ou retirer ?",
                                     "rapport d'entreprise : compte de résultat par marque", -sum(historique) / 100.0))

    # CO-AVEUGLE : aucune étude sur un marché où l'entreprise est présente, depuis k périodes.
    k = int(seuils["periodes_sans_etude"])
    if t >= k:
        marches = {mm for mm, d in act["marches"].items() if any(x["entreprise"] == vue.entreprise for x in d["marques"])}
        for marche in sorted(marches):
            if not any(e["marche"] == marche for p in range(t - k + 1, t + 1) for e in vue.etudes[p]):
                nom_marche = str(registre.monde["marches"][marche].get("nom", marche)).split(" (")[0]
                messages.append(_message("CO-AVEUGLE", "information", "A2",
                                         f"Vous décidez sans données récentes sur le marché {nom_marche} : aucune étude depuis {k} périodes.",
                                         "catalogue des études"))

    # CO-PROMESSE : perception estimée (E5) nettement au-dessus de ce que laisse attendre la valeur physique.
    e5 = [e for e in vue.etudes[t] if e["type"] == "E5" and not e.get("sans_objet")]
    for e in e5:
        par_attribut: dict[str, list[tuple[str, float, float]]] = {}
        for l in e["tableaux"]["physique_perception"]:
            par_attribut.setdefault(l["attribut"], []).append((l["marque"], l["valeur_physique"], l["perception"]))
        for attribut, pts in sorted(par_attribut.items()):
            if len(pts) < 3:
                continue
            xs = [math.log(max(x, 1e-9)) for _b, x, _q in pts]
            qs = [q for _b, _x, q in pts]
            mx, mq = sum(xs) / len(xs), sum(qs) / len(qs)
            vx = sum((x - mx) ** 2 for x in xs)
            pente = sum((x - mx) * (q - mq) for x, q in zip(xs, qs)) / vx if vx > 0 else 0.0
            for (b, _x, q), x in zip(pts, xs):
                if b in mes_marques and q - (mq + pente * (x - mx)) > 0.75:
                    messages.append(_message("CO-PROMESSE", "attention", "B3",
                                             f"Sur « {attribut} », {noms[b]} est perçue nettement au-dessus de ce que laisse attendre "
                                             "son produit. Votre communication promet-elle plus que le produit ? Attention à la déception.",
                                             "étude E5 : relation caractéristique physique → perception"))

    # CO-NOTO : baisse de notoriété mesurée (E1) après une baisse du budget média.
    e1 = vue.etudes_de_type("E1")
    if len(e1) >= 2 and e1[-1]["periode"] == t:
        dernier, avant = e1[-1], next((e for e in reversed(e1[:-1]) if e["marche"] == e1[-1]["marche"]), None)
        if avant is not None:
            for b in mes_marques:
                n1 = next((l["assistee"] for l in dernier["tableaux"]["notoriete"] if l["marque"] == b and l["segment"] == "total"), None)
                n0 = next((l["assistee"] for l in avant["tableaux"]["notoriete"] if l["marque"] == b and l["segment"] == "total"), None)
                d_t = (vue.rapports[t]["decisions"] or {}).get("mix", {}).get(b, {}).get("pub", {}).get("budget")
                d_p = (vue.rapports[avant["periode"]]["decisions"] or {}).get("mix", {}).get(b, {}).get("pub", {}).get("budget")
                if None not in (n0, n1, d_t, d_p) and n1 < n0 - 0.02 and d_t < d_p:
                    messages.append(_message("CO-NOTO", "attention", "B2",
                                             f"La notoriété mesurée de {noms[b]} baisse ; votre budget média aussi.", "étude E1"))

    # CO-CODEQ : marché Codeq qui grandit (prévision E14 ou entrée d'un concurrent) et aucun projet Codeq.
    if t >= int(seuils["tour_alerte_codeq"]) and "codeq" in act["marches"]:
        projets_codeq = [p for p in rap["projets"] if p.get("marche") == "codeq"]
        signal = any(m["entreprise"] != vue.entreprise for m in act["marches"]["codeq"]["marques"])
        for e in vue.etudes_de_type("E14", "codeq"):
            tot = {l["horizon"]: l["acheteurs_potentiels"] for l in e["tableaux"]["prevision"] if l["segment"] == "total"}
            signal |= tot.get("t+5", 0.0) > tot.get("t+1", 0.0) > 0
        if signal and not projets_codeq:
            messages.append(_message("CO-CODEQ", "attention", "A4, D3", "Le marché Codeq grandit. Quel est votre plan ?",
                                     "étude E14 ; actualités du marché"))

    # CO-PREV : erreur de prévision du journal > seuil, ou intervalle manqué deux fois de suite.
    alpha = float(registre.valeur("m11.alpha_intervalle"))
    ev = evaluer_journal(vue, t, alpha)
    ev_p = evaluer_journal(vue, t - 1, alpha) if t > 0 else None
    if ev is not None and (ev["mape"] > seuils["erreur_prevision"] or
                           (ev_p is not None and ev["couverture"] == 0 and ev_p["couverture"] == 0)):
        messages.append(_message("CO-PREV", "attention", "G1",
                                 f"Vos prévisions s'écartent en moyenne de {ev['mape']:.0%} du réalisé. Quelle hypothèse était fausse ?",
                                 "journal : prévu / réalisé"))
    return messages


def coach(vue: VueEquipe, registre: Any, profil: str = "master") -> dict[str, Any]:
    """Messages du coach pour la période de la vue. Tous les messages sont journalisés ; au plus N sont affichés
    (gravité, puis enjeu en euros), et aucun si le profil masque le coach."""
    if not isinstance(vue, VueEquipe):
        raise TypeError("le coach ne lit que la vue d'équipe 𝓘_{f,t}")
    tous = sorted(_regles(vue, registre), key=lambda m: (GRAVITES[m["gravite"]], -m["enjeu"], m["id"]))
    actif = coach_actif(registre, profil, vue.periode)
    n = int(registre.valeur("m11.coach_max_messages")) if actif else 0
    return {"actif": actif, "affiches": tous[:n], "journalises": tous}
