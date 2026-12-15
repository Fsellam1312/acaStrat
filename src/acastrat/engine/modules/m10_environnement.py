"""M10 — Environnement (`M10-environnement-et-evenements.md`).

Inflation et indice des prix (§4.1), conjoncture y_t, alternatives gratuites Φ_t, dérive des besoins
(§4.2 : tendances de scénario, influence bornée des acteurs du marché, effets d'événements), prix de
référence des segments (§4.3), prix du calcul et générations de GPU (§4.4), réglementation (§4.5) et
catalogue d'événements (§4.6) programmés par le scénario ou déclenchés depuis la console (§4.7).

Les événements annoncés sont conservés dans l'état (`evenements`, public) avec leurs paramètres
normalisés : tous les effets s'en déduisent, ce qui rend la partie rejouable à l'identique. Aucun aléa.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from ..erreurs import ErreurDecision, ErreurScenario
from ..etat import EtatEnvironnement, figer
from ..registre import Registre
from .communs import (
    attributs_du_marche,
    marche_du_segment,
    par_segment,
    segments_du_marche,
    trajectoire,
)
from .contexte import Contexte, Sortie

REG, GPU, FREE, MACRO, INCIDENT, COST, PRIX, CODEQ = (
    "EV-REG", "EV-GPU", "EV-FREE", "EV-MACRO", "EV-INCIDENT", "EV-COST", "EV-PRIX", "EV-CODEQ",
)
CODES = (REG, GPU, FREE, MACRO, INCIDENT, COST, PRIX, CODEQ)
CATEGORIES_COUTS = ("medias", "commerciaux")
LIBELLES = {
    REG: "Réglementation", GPU: "Nouvelle génération de GPU", FREE: "Montée des alternatives gratuites",
    MACRO: "Prévision conjoncturelle", INCIDENT: "Incident de sécurité sectoriel", COST: "Hausse de coûts",
    PRIX: "Contrôle des prix", CODEQ: "Accélérateur d'adoption Codeq",
}


def inflation(registre: Registre, periode: int) -> float:
    return trajectoire(registre, "m10.inflation", periode)


# ----------------------------------------------------------------------------------------
# §4.6 Catalogue d'événements : normalisation et contrôle (préavis, bornes)
# ----------------------------------------------------------------------------------------
def _nombre(brut: Mapping[str, Any], cle: str, chemin: str, bas: float, haut: float, defaut: Any = None,
            strict_bas: bool = False) -> float:
    v = brut.get(cle, defaut)
    if v is None:
        raise ErreurDecision(f"{chemin}.{cle}", "valeur requise")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ErreurDecision(f"{chemin}.{cle}", "nombre attendu")
    if v < bas or v > haut or (strict_bas and v <= bas):
        borne = f"]{bas} ; {haut}]" if strict_bas else f"[{bas} ; {haut}]"
        raise ErreurDecision(f"{chemin}.{cle}", f"{v} hors des bornes autorisées {borne}")
    return float(v)


def _marche(registre: Registre, brut: Mapping[str, Any], chemin: str) -> str:
    m = brut.get("marche")
    if m not in registre.monde["marches"]:
        raise ErreurDecision(f"{chemin}.marche", f"marché inconnu : {m!r}")
    return str(m)


def _segments(registre: Registre, brut: Mapping[str, Any], chemin: str, admis: Sequence[str], defaut: Sequence[str]) -> list[str]:
    segs = brut.get("segments", brut.get("perimetre"))
    if segs is None:
        return sorted(defaut)
    if isinstance(segs, str) or not isinstance(segs, Sequence) or not segs:
        raise ErreurDecision(f"{chemin}.segments", "liste de segments non vide attendue")
    inconnus = sorted(set(segs) - set(admis))
    if inconnus:
        raise ErreurDecision(f"{chemin}.segments", f"segment(s) hors du périmètre possible : {inconnus}")
    return sorted(set(segs))


def attribut_regule(registre: Registre, marche: str) -> str:
    attributs = registre.monde["marches"][marche]["attributs"]
    return next(k for k, v in attributs.items() if v.get("regulable"))


def _tous_segments(registre: Registre) -> list[str]:
    return [s for m in sorted(registre.monde["marches"]) for s in segments_du_marche(registre, m)]


CLES = {
    REG: {"marche", "attribut", "seuil", "perimetre", "segments", "sanction", "taux"},
    GPU: {"saut"},
    FREE: {"saut", "segments"},
    MACRO: {"croissances"},
    INCIDENT: {"marche", "saut_ideal", "hausse_importance", "attributs", "segments"},
    COST: {"categorie", "variation"},
    PRIX: {"hausse_max", "duree", "marches"},
    CODEQ: {"hausse"},
}
COMMUNES = {"code", "type", "periode", "periode_effet", "periode_annonce", "id", "libelle"}


def normaliser_evenement(registre: Registre, brut: Mapping[str, Any], annonce: int, ident: str, chemin: str) -> dict[str, Any]:
    """Événement complet {id, code, periode_annonce, periode_effet, paramètres…}, ou ErreurDecision.

    Le préavis minimal (t_e − t_a) et les bornes de chaque paramètre sont vérifiés à la saisie (§4.6, §4.7).
    """
    if not isinstance(brut, Mapping):
        raise ErreurDecision(chemin, "événement attendu (dictionnaire)")
    code = brut.get("code")
    if code not in CODES:
        raise ErreurDecision(f"{chemin}.code", f"événement inconnu : {code!r} (catalogue : {', '.join(CODES)})")
    inconnues = sorted(set(brut) - COMMUNES - CLES[code])
    if inconnues:
        raise ErreurDecision(chemin, f"paramètre(s) inconnu(s) pour {code} : {inconnues}")
    bornes = registre.groupe("m10.evenements")
    reg = registre.groupe("m10.reglementation")
    p: dict[str, Any] = {}
    if code == REG:
        marche = _marche(registre, brut, chemin)
        attribut = brut.get("attribut", attribut_regule(registre, marche))
        definition = registre.monde["marches"][marche]["attributs"].get(attribut)
        if definition is None or not definition.get("regulable"):
            raise ErreurDecision(f"{chemin}.attribut", f"{attribut!r} n'est pas un attribut réglementable de {marche}")
        bas, haut = definition["plage"]
        sanction = brut.get("sanction", reg["sanction_defaut"])
        if sanction not in ("exclusion", "amende"):
            raise ErreurDecision(f"{chemin}.sanction", "exclusion ou amende attendue")
        p = {
            "marche": marche, "attribut": attribut, "seuil": _nombre(brut, "seuil", chemin, bas, haut),
            "segments": _segments(registre, brut, chemin, segments_du_marche(registre, marche), reg["perimetre_defaut"][marche]),
            "sanction": sanction,
        }
        if sanction == "amende":
            p["taux"] = _nombre(brut, "taux", chemin, 0.05, 0.30, reg["taux_amende"])
        preavis_min, preavis_defaut = int(reg["preavis_min"]), int(reg["preavis_defaut"])
    elif code == GPU:
        bas, haut = registre.parametre("m10.saut_generation_gpu").bornes or (0.0, 0.5)
        p = {"saut": _nombre(brut, "saut", chemin, bas, haut, registre.valeur("m10.saut_generation_gpu", None))}
        preavis_min = preavis_defaut = 1
    elif code == FREE:
        p = {"saut": _nombre(brut, "saut", chemin, 0.0, float(bornes["saut_gratuit_max"]), strict_bas=True),
             "segments": _segments(registre, brut, chemin, _tous_segments(registre), _tous_segments(registre))}
        preavis_min = preavis_defaut = 1
    elif code == MACRO:
        ys = brut.get("croissances")
        n_max = int(bornes["macro_periodes_max"])
        if isinstance(ys, str) or not isinstance(ys, Sequence) or not 1 <= len(ys) <= n_max:
            raise ErreurDecision(f"{chemin}.croissances", f"liste de 1 à {n_max} taux de croissance attendue")
        bas, haut = registre.parametre("m10.croissance_pib").bornes or (-0.05, 0.06)
        p = {"croissances": [_nombre({"y": y}, "y", f"{chemin}.croissances[{i}]", bas, haut) for i, y in enumerate(ys)]}
        preavis_min = preavis_defaut = 1
    elif code == INCIDENT:
        marche = _marche(registre, brut, chemin)
        possibles = [k for k, v in registre.monde["marches"][marche]["attributs"].items() if v.get("regulable")]
        possibles += [k for k in ("prudence",) if k in registre.monde["marches"][marche]["attributs"]]
        attributs = brut.get("attributs", possibles)
        if isinstance(attributs, str) or not attributs or set(attributs) - set(possibles):
            raise ErreurDecision(f"{chemin}.attributs", f"attributs de sécurité de {marche} attendus : {possibles}")
        p = {
            "marche": marche, "attributs": sorted(set(attributs)),
            "saut_ideal": _nombre(brut, "saut_ideal", chemin, 0.0, float(bornes["incident_ideal_max"]), bornes["incident_ideal_max"]),
            "hausse_importance": _nombre(brut, "hausse_importance", chemin, 0.0, float(bornes["incident_importance_max"]),
                                         bornes["incident_importance_max"]),
            "segments": _segments(registre, brut, chemin, segments_du_marche(registre, marche), segments_du_marche(registre, marche)),
        }
        preavis_min = preavis_defaut = 0
    elif code == COST:
        categorie = brut.get("categorie")
        if categorie not in CATEGORIES_COUTS:
            raise ErreurDecision(f"{chemin}.categorie", f"catégorie de coûts attendue : {', '.join(CATEGORIES_COUTS)}")
        m = float(bornes["variation_cout_max"])
        p = {"categorie": categorie, "variation": _nombre(brut, "variation", chemin, -m, m)}
        if p["variation"] == 0:
            raise ErreurDecision(f"{chemin}.variation", "variation non nulle attendue")
        preavis_min = preavis_defaut = 0 if abs(p["variation"]) <= float(bornes["cout_sans_preavis_max"]) else 1
    elif code == PRIX:
        marches = brut.get("marches", sorted(registre.monde["marches"]))
        if isinstance(marches, str) or not marches or set(marches) - set(registre.monde["marches"]):
            raise ErreurDecision(f"{chemin}.marches", "liste de marchés attendue")
        duree = brut.get("duree", 1)
        if isinstance(duree, bool) or not isinstance(duree, int) or not 1 <= duree <= int(bornes["controle_prix_duree_max"]):
            raise ErreurDecision(f"{chemin}.duree", f"durée entière de 1 à {bornes['controle_prix_duree_max']} périodes attendue")
        p = {"hausse_max": _nombre(brut, "hausse_max", chemin, 0.0, float(registre.valeur("partie.max_variation_prix"))),
             "duree": duree, "marches": sorted(set(marches))}
        preavis_min = preavis_defaut = 1
    else:  # CODEQ
        p = {"hausse": _nombre(brut, "hausse", chemin, 0.0, float(bornes["acceleration_codeq_max"]), strict_bas=True)}
        preavis_min = preavis_defaut = 0
    effet = brut.get("periode_effet", annonce + preavis_defaut)
    if isinstance(effet, bool) or not isinstance(effet, int):
        raise ErreurDecision(f"{chemin}.periode_effet", "période entière attendue")
    if effet - annonce < preavis_min:
        raise ErreurDecision(
            f"{chemin}.periode_effet",
            f"préavis insuffisant : {code} exige au moins {preavis_min} période(s) entre l'annonce (période {annonce}) "
            f"et l'effet (période {effet})",
        )
    return {"id": ident, "code": code, "libelle": LIBELLES[code], "periode_annonce": annonce, "periode_effet": effet, **p}


def evenements_annonces(registre: Registre, periode: int, actions_console: Sequence[Any] = ()) -> list[dict[str, Any]]:
    """Événements annoncés en `periode` : programmés par le scénario, puis déclenchés depuis la console."""
    sortie = []
    for i, brut in enumerate(registre.valeur("m10.evenements_programmes", None) or []):
        if int(brut.get("periode_annonce", -1)) != periode:
            continue
        try:
            sortie.append(normaliser_evenement(registre, brut, periode, f"EV{periode}-S{i}", f"m10.evenements_programmes[{i}]"))
        except ErreurDecision as exc:
            raise ErreurScenario(str(exc)) from exc
    for i, a in enumerate(actions_console):
        if not isinstance(a, Mapping) or a.get("type") != "evenement" or int(a.get("periode", periode)) != periode:
            continue
        sortie.append(normaliser_evenement(registre, a, periode, f"EV{periode}-C{i}", f"console[{i}]"))
    return sortie


def verifier_programmes(registre: Registre) -> None:
    """Contrôle à l'ouverture de la partie de tous les événements programmés par le scénario."""
    for i, brut in enumerate(registre.valeur("m10.evenements_programmes", None) or []):
        if not isinstance(brut, Mapping) or not isinstance(brut.get("periode_annonce"), int) or brut["periode_annonce"] < 0:
            raise ErreurScenario(f"m10.evenements_programmes[{i}] : periode_annonce entière ≥ 0 requise")
        try:
            normaliser_evenement(registre, brut, brut["periode_annonce"], f"S{i}", f"m10.evenements_programmes[{i}]")
        except ErreurDecision as exc:
            raise ErreurScenario(str(exc)) from exc


# ----------------------------------------------------------------------------------------
# Effets des événements (fonctions pures de la liste des événements annoncés)
# ----------------------------------------------------------------------------------------
def de_code(evenements: Sequence[Mapping[str, Any]], code: str) -> list[Mapping[str, Any]]:
    return [e for e in evenements if e["code"] == code]


def en_vigueur(e: Mapping[str, Any], periode: int) -> bool:
    return periode >= e["periode_effet"]


def croissance_pib(registre: Registre, evenements: Sequence[Mapping[str, Any]], periode: int) -> float:
    """y_t : trajectoire du scénario, remplacée par la dernière prévision EV-MACRO qui couvre la période."""
    y = trajectoire(registre, "m10.croissance_pib", periode)
    for e in de_code(evenements, MACRO):
        k = periode - e["periode_effet"]
        if 0 <= k < len(e["croissances"]):
            y = float(e["croissances"][k])
    return y


def multiplicateur_cout(evenements: Sequence[Mapping[str, Any]], categorie: str, periode: int) -> float:
    """Effet cumulé des EV-COST en vigueur sur une catégorie de coûts indexés (médias, commerciaux)."""
    f = 1.0
    for e in de_code(evenements, COST):
        if e["categorie"] == categorie and en_vigueur(e, periode):
            f *= 1.0 + float(e["variation"])
    return f


def saut_gratuit(evenements: Sequence[Mapping[str, Any]], segment: str, periode: int) -> float:
    """Hausse cumulée de Φ due aux EV-FREE en vigueur pour le segment."""
    return sum(float(e["saut"]) for e in de_code(evenements, FREE) if en_vigueur(e, periode) and segment in e["segments"])


def hausse_prix_max(evenements: Sequence[Mapping[str, Any]], marche: str, periode: int) -> float | None:
    """Hausse de prix maximale autorisée par un contrôle des prix (EV-PRIX), ou None."""
    valeurs = [float(e["hausse_max"]) for e in de_code(evenements, PRIX)
               if marche in e["marches"] and e["periode_effet"] <= periode < e["periode_effet"] + e["duree"]]
    return min(valeurs) if valeurs else None


def acceleration_codeq(evenements: Sequence[Mapping[str, Any]], periode: int) -> float:
    """Multiplicateur de l'éveil spontané de Codeq pendant la période (EV-CODEQ, effet ponctuel)."""
    f = 1.0
    for e in de_code(evenements, CODEQ):
        if e["periode_effet"] == periode:
            f *= 1.0 + float(e["hausse"])
    return f


def reglementations(evenements: Sequence[Mapping[str, Any]], marche: str | None = None) -> list[Mapping[str, Any]]:
    return [e for e in de_code(evenements, REG) if marche is None or e["marche"] == marche]


def generations(registre: Registre, evenements: Sequence[Mapping[str, Any]] = ()) -> dict[int, float]:
    """Période -> baisse du prix du calcul due à une nouvelle génération de GPU (scénario et EV-GPU)."""
    sortie: dict[int, float] = {}
    programmees = registre.valeur("m10.generations_gpu", None) or []
    if programmees:
        phi = float(registre.valeur("m10.saut_generation_gpu"))
        sortie.update({int(t): phi for t in programmees})
    for e in de_code(evenements, GPU):
        sortie[int(e["periode_effet"])] = float(e["saut"])
    return sortie


def prix_calcul(registre: Registre, periode: int, evenements: Sequence[Mapping[str, Any]] = ()) -> dict[str, float]:
    """Prix du calcul en période t (§4.4) : cloud réservé, achat de parc et exploitation, en € par UC.

    Baisse tendancielle g_c chaque année et saut φ_gen aux générations de GPU annoncées. Le prix
    d'achat du parc par UC est tel qu'à pleine utilisation, sur sa durée de vie, le coût complet
    (amortissement + charge de capital moyenne + exploitation) vaille ratio × cloud réservé (M07 §4.4).
    """
    cloud0 = registre.valeur("m07.cout_cloud_initial", None)
    if cloud0 is None:
        return {}
    opex0 = float(registre.valeur("m07.opex_initial"))
    duree = int(registre.valeur("m07.duree_vie_parc"))
    r = float(registre.valeur("m10.cout_capital_groupe"))
    ratio = float(registre.valeur("m07.ratio_cout_parc_cloud"))
    # coût annuel moyen par € d'achat : 1/durée (amortissement) + r · VNC moyenne (début de période) / prix
    vnc_moyenne = sum(1.0 - a / duree for a in range(duree)) / duree
    parc0 = (ratio * float(cloud0) - opex0) / (1.0 / duree + r * vnc_moyenne)
    facteur = 1.0
    if periode > 0:
        g = float(registre.valeur("m10.baisse_calcul"))
        sauts = generations(registre, evenements)
        for t in range(1, periode + 1):
            facteur *= (1.0 - g) * (1.0 - sauts.get(t, 0.0))
    return {"cloud": float(cloud0) * facteur, "parc": parc0 * facteur, "opex": opex0 * facteur}


# ----------------------------------------------------------------------------------------
# États
# ----------------------------------------------------------------------------------------
def _segments_decrits(registre: Registre) -> list[str]:
    """Segments dont le scénario fournit les besoins."""
    ideaux = registre.valeur("m10.ideaux_initiaux", None) or {}
    return sorted(ideaux)


def _verifier_tendances(registre: Registre) -> None:
    vmax = float(registre.valeur("m10.derive_ideaux_max"))
    for s, par_k in (registre.valeur("m10.tendances_ideaux", None) or {}).items():
        attributs = attributs_du_marche(registre, marche_du_segment(registre, s))
        for k, v in par_k.items():
            if k not in attributs:
                raise ErreurScenario(f"m10.tendances_ideaux.{s} : attribut inconnu {k!r}")
            if abs(float(v)) > vmax + 1e-12:
                raise ErreurScenario(f"m10.tendances_ideaux.{s}.{k} : |{v}| dépasse la dérive maximale {vmax}")


def environnement_initial(registre: Registre) -> EtatEnvironnement:
    segments = _segments_decrits(registre)
    ideaux = registre.valeur("m10.ideaux_initiaux", None) or {}
    importances = registre.valeur("m10.importances_initiales", None) or {}
    prix = registre.valeur("m10.prix_ideal_initial", None) or {}
    _verifier_tendances(registre)
    verifier_programmes(registre)
    evenements = evenements_annonces(registre, 0)
    return EtatEnvironnement(
        inflation=0.0,
        ipc=1.0,
        ipc_suivant=1.0 + inflation(registre, 1),
        croissance_pib=croissance_pib(registre, evenements, 0),
        alternatives_gratuites=trajectoire(registre, "m10.alternatives_gratuites", 0) if segments else 0.0,
        ideaux=figer({s: dict(ideaux[s]) for s in segments}),
        importances=figer({s: dict(importances[s]) for s in segments}),
        prix_ideal=figer({s: float(prix[s]) for s in segments}),
        prix_calcul=figer(prix_calcul(registre, 0, evenements)),
        prix_calcul_suivant=figer(prix_calcul(registre, 1, evenements)),
        evenements=figer(evenements),
        croissance_pib_suivante=croissance_pib(registre, evenements, 1),
    )


def prix_de_reference(registre: Registre, segment: str, precedent: float, pi_t: float, prix_paye: float | None) -> float:
    """ln p̂_t = ln p̂_{t−1} + ζ_π ln(1 + π_t) + d_s + α_ref (ln p̄_{t−1} − ln p̂_{t−1}), variation bornée (§4.3)."""
    zeta = registre.valeur("m10.transmission_inflation")
    d_s = float(par_segment(registre, "m10.pression_prix", segment))
    alpha = registre.valeur("m10.adaptation_prix_ref")
    borne = math.log(1.0 + registre.valeur("m10.variation_prix_ref_max"))
    delta = zeta * math.log(1.0 + pi_t) + d_s
    if prix_paye is not None and prix_paye > 0:
        delta += alpha * (math.log(prix_paye) - math.log(precedent))
    return precedent * math.exp(min(max(delta, -borne), borne))


def influence_acteurs(registre: Registre, segment: str, ideal: Mapping[str, float], precedent: Any) -> dict[str, float]:
    """Ψ_{s,k,t} = clip(υ Σ_b w_b (q_{b,k,t−1} − z̄_{s,k,t−1}), ±Ψ^max) (§4.2).

    w_b ∝ part de marché de b dans s × pression publicitaire de b sur s (adstock total), en t−1.
    """
    upsilon = float(registre.valeur("m10.education_marche"))
    psi_max = float(registre.valeur("m10.education_marche_max"))
    marche = precedent.sous_etats.get("marche")
    com = precedent.sous_etats.get("communication")
    per = precedent.sous_etats.get("perceptions")
    if upsilon == 0 or marche is None or com is None or per is None:
        return {}
    ventes = {b: sum(par_seg.get(segment, {}).values()) for b, par_seg in marche.ventes.items() if segment in par_seg}
    total = sum(ventes.values())
    if total <= 0:
        return {}
    poids = {b: (q / total) * sum(com.adstock.get(b, {}).get(segment, {}).values()) for b, q in ventes.items()}
    somme = sum(poids.values())
    if somme <= 0:
        return {}
    return {
        k: max(-psi_max, min(psi_max, upsilon * sum(w / somme * (per.perceptions[b][k] - z) for b, w in poids.items())))
        for k, z in ideal.items()
    }


def deriver_besoins(registre: Registre, prec: EtatEnvironnement, precedent_complet: Any, evenements: Sequence[Mapping[str, Any]],
                    periode: int) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, float]]]:
    """Idéaux z̄_t et importances ω̄_t de chaque segment (§4.2)."""
    tendances = registre.valeur("m10.tendances_ideaux", None) or {}
    tendances_imp = registre.valeur("m10.tendances_importances", None) or {}
    incidents = [e for e in de_code(evenements, INCIDENT) if e["periode_effet"] == periode]
    ideaux, importances = {}, {}
    for s, z in prec.ideaux.items():
        psi = influence_acteurs(registre, s, z, precedent_complet)
        nouveau = {}
        for k, v in z.items():
            saut = sum(float(e["saut_ideal"]) for e in incidents if s in e["segments"] and k in e["attributs"])
            x = v + float(tendances.get(s, {}).get(k, 0.0)) + psi.get(k, 0.0) + saut
            nouveau[k] = min(7.0, max(1.0, x))
        ideaux[s] = nouveau
        w = prec.importances[s]
        brut = {}
        for k, v in w.items():
            x = max(0.0, v + float(tendances_imp.get(s, {}).get(k, 0.0)))
            for e in incidents:
                if s in e["segments"] and k in e["attributs"]:
                    x *= 1.0 + float(e["hausse_importance"])
            brut[k] = x
        somme, cible = sum(brut.values()), sum(w.values())
        importances[s] = {k: x * cible / somme for k, x in brut.items()} if somme > 0 else dict(w)
    return ideaux, importances


def executer(ctx: Contexte) -> Sortie:
    registre = ctx.registre
    prec: EtatEnvironnement = ctx.precedent.sous_etat("env")
    marche_prec = ctx.precedent.sous_etats.get("marche")
    prix_payes = marche_prec.prix_payes if marche_prec is not None else {}
    t = ctx.periode
    evenements = (*prec.evenements, *(figer(e) for e in evenements_annonces(registre, t, ctx.actions_console)))
    pi_t = inflation(registre, t)
    ideaux, importances = deriver_besoins(registre, prec, ctx.precedent, evenements, t)
    env = EtatEnvironnement(
        inflation=pi_t,
        ipc=prec.ipc_suivant,
        ipc_suivant=prec.ipc_suivant * (1.0 + inflation(registre, t + 1)),
        croissance_pib=croissance_pib(registre, evenements, t),
        alternatives_gratuites=trajectoire(registre, "m10.alternatives_gratuites", t) if prec.ideaux else 0.0,
        ideaux=figer(ideaux),
        importances=figer(importances),
        prix_ideal=figer(
            {s: prix_de_reference(registre, s, p, pi_t, prix_payes.get(s)) for s, p in prec.prix_ideal.items()}
        ),
        prix_calcul=figer(prix_calcul(registre, t, evenements)),
        prix_calcul_suivant=figer(prix_calcul(registre, t + 1, evenements)),
        evenements=tuple(evenements),
        croissance_pib_suivante=croissance_pib(registre, evenements, t + 1),
    )
    return Sortie(sous_etats={"env": env})
