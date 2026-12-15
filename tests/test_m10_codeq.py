"""E10 — Codeq (marché émergent, diffusion) et événements M10.

Critère d'acceptation (plan §5) : courbe de diffusion en S ; entrée tardive possible mais plus coûteuse.
Journal D28.
"""

import copy
import itertools

import numpy as np
import pytest

from acastrat.engine.bots import ConfigBot
from acastrat.engine.erreurs import ErreurDecision, ErreurScenario
from acastrat.engine.graines import Graines
from acastrat.engine.modules import m06_rd as m06
from acastrat.engine.modules import m09_etudes as m09
from acastrat.engine.modules import m10_environnement as m10
from acastrat.engine.modules import m11_rapports as m11
from acastrat.engine.modules.communs import par_segment
from acastrat.engine.modules.m01_choix import (
    Offre,
    archetypes,
    canaux,
    distribution_stationnaire,
    parametres_segment,
    probabilites,
    v0_offre_reference,
)
from acastrat.engine.pipeline import etat_initial, simuler_partie
from acastrat.engine.population import tirer_population
from acastrat.engine.tournoi import jouer_partie

SPEC = {"F1": {"autonomie": 9, "precision": 70, "integrations": 8, "vitesse": 6, "conformite": 3},
        "F2": {"autonomie": 6, "precision": 70, "integrations": 15, "vitesse": 8, "conformite": 4},
        "F3": {"autonomie": 4, "precision": 75, "integrations": 30, "vitesse": 5, "conformite": 8}}
SEGMENTS_PUB = {"F3": {"equipes_entreprise": 0.8, "startups": 0.2}}
PRIX = {"F1": 280.0, "F2": 280.0, "F3": 450.0}
PUB = {"F1": 1_500_000, "F2": 1_500_000, "F3": 3_000_000}
CODEQ = ("pionniers", "startups", "equipes_entreprise")


# ----------------------------------------------------------------------------------------
# Outils : une équipe entre sur Codeq (projet au tour t − 1, lancement au tour t)
# ----------------------------------------------------------------------------------------
def _entree(scenario, registre, f, t, facteur_prix=1.0):
    projet = f"{f}-PC-001"
    br = m06.budget_requis(registre, "codeq", SPEC[f], None, [], 1.02 ** (t - 1))
    d1 = copy.deepcopy(dict(scenario.decisions_initiales[f]))
    d1["rd"] = [{"projet": projet, "nouveau": True, "nom": f"Code {f}", "marche": "codeq", "x": SPEC[f],
                 "intensite_visee": "minimale", "budget": br / 100 * 1.05 + 1}]
    for mix in d1["mix"].values():
        mix["pub"] = dict(mix["pub"], budget=mix["pub"]["budget"] * 0.5)
    d2 = copy.deepcopy(dict(scenario.decisions_initiales[f]))
    d2["portefeuille"] = [{"action": "lancer", "marche": "codeq", "nom": f"Code {f}", "projet": projet}]
    b = f"{f}-C-01"
    d2["mix"][b] = {"prix": PRIX[f] * facteur_prix, "plan_capacite": 400_000,
                    "pub": {"budget": PUB[f], "part_recherche": 0.05,
                            "segments": SEGMENTS_PUB.get(f, {"pionniers": 0.5, "startups": 0.3, "equipes_entreprise": 0.2}),
                            "medias": {"contenus": 0.4, "rp_influence": 0.3, "digital_payant": 0.3}}}
    d2["force_commerciale"][b] = {"etp_grands_comptes": 2, "etp_integrateurs": 3, "budget_app": 100_000, "budget_direct": 300_000}
    return {t - 1: d1, t: d2}


def _jouer(scenario, registre, lancements, n=9, facteur_prix=1.0, console=None):
    decisions, actions = {}, {p: list(a) for p, a in (console or {}).items()}
    for f, t in lancements.items():
        for p, d in _entree(scenario, registre, f, t, facteur_prix).items():
            decisions.setdefault(p, {})[f] = d
        # le groupe prête de quoi financer le premier projet Codeq
        actions.setdefault(t - 1, []).append({"type": "pret", "entreprise": f, "montant": 8_000_000, "taux": 0.05, "duree": 3})
    return simuler_partie(scenario, registre, 1, n, decisions, actions)


def _ventes(etat, marque=None, marche="codeq"):
    port, v = etat.sous_etat("portefeuille"), etat.sous_etat("marche").ventes
    marques = [marque] if marque else [m.id for m in port.actives() if m.marche == marche]
    return sum(sum(c.values()) for b in marques for c in v.get(b, {}).values())


def _ventes_segments(etat, marche, segments):
    port, v = etat.sous_etat("portefeuille"), etat.sous_etat("marche").ventes
    return sum(sum(v.get(m.id, {}).get(s, {}).values()) for m in port.actives() if m.marche == marche for s in segments)


@pytest.fixture(scope="module")
def sans_marque(scenario, registre):
    return simuler_partie(scenario, registre, 1, 6)


@pytest.fixture(scope="module")
def diffusion(scenario, registre):
    return _jouer(scenario, registre, {"F1": 2, "F2": 3})


# ----------------------------------------------------------------------------------------
# M10 §4.6 : catalogue d'événements (contrôles)
# ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("brut, message", [
    ({"code": "EV-REG", "marche": "dialoq", "seuil": 6, "periode_effet": 1}, "préavis insuffisant"),
    ({"code": "EV-COST", "categorie": "medias", "variation": 0.5}, "variation"),
    ({"code": "EV-GPU", "saut": 0.35, "periode_effet": 2, "inconnu": 1}, "inconnu"),
    ({"code": "EV-XYZ"}, "code"),
    ({"code": "EV-REG", "marche": "dialoq", "attribut": "securite", "seuil": 12, "periode_effet": 4}, "seuil"),
])
def test_evenement_console_refuse(scenario, registre, brut, message):
    with pytest.raises(ErreurDecision) as e:
        simuler_partie(scenario, registre, 1, 1, actions_console={1: [{"type": "evenement", **brut}]})
    assert message in str(e.value)


def test_evenement_programme_refuse(scenario, registre):
    r = registre.avec_surcharges({"m10.evenements_programmes": [{"code": "EV-GPU", "periode_annonce": 2, "periode_effet": 2}]},
                                 {"m10.evenements_programmes": "test"})
    with pytest.raises(ErreurScenario):
        m10.environnement_initial(r)


def test_effets_derives_des_evenements(registre):
    """Les effets sont des fonctions pures de la liste publique des événements (rejeu exact)."""
    ev = [m10.normaliser_evenement(registre, b, 1, f"EV1-C{i}", f"console[{i}]") for i, b in enumerate([
        {"code": "EV-COST", "categorie": "commerciaux", "variation": 0.10, "periode_effet": 2},
        {"code": "EV-PRIX", "hausse_max": 0.05, "duree": 2, "periode_effet": 2},
        {"code": "EV-MACRO", "croissances": [-0.02, 0.0], "periode_effet": 2},
        {"code": "EV-CODEQ", "hausse": 0.5, "periode_effet": 2},
        {"code": "EV-GPU", "saut": 0.35, "periode_effet": 3},
        {"code": "EV-FREE", "saut": 0.1, "segments": ["etudiants"], "periode_effet": 2},
    ])]
    assert m10.multiplicateur_cout(ev, "commerciaux", 1) == 1.0
    assert m10.multiplicateur_cout(ev, "commerciaux", 4) == pytest.approx(1.10)
    assert m10.multiplicateur_cout(ev, "medias", 4) == 1.0
    assert m10.hausse_prix_max(ev, "dialoq", 1) is None
    assert m10.hausse_prix_max(ev, "dialoq", 3) == pytest.approx(0.05)
    assert m10.hausse_prix_max(ev, "dialoq", 4) is None
    assert m10.croissance_pib(registre, ev, 2) == pytest.approx(-0.02)
    assert m10.croissance_pib(registre, ev, 4) == pytest.approx(m10.croissance_pib(registre, (), 4))
    assert m10.acceleration_codeq(ev, 2) == pytest.approx(1.5) and m10.acceleration_codeq(ev, 3) == 1.0
    assert m10.generations(registre, ev)[3] == pytest.approx(0.35)
    assert m10.saut_gratuit(ev, "etudiants", 2) == pytest.approx(0.1) and m10.saut_gratuit(ev, "pme", 2) == 0.0


def test_preavis_cout_sans_preavis_admis(registre):
    petit = registre.valeur("m10.evenements.cout_sans_preavis_max")
    e = m10.normaliser_evenement(registre, {"code": "EV-COST", "categorie": "medias", "variation": petit}, 3, "EV3-C0", "c")
    assert e["periode_effet"] == 3
    with pytest.raises(ErreurDecision):
        m10.normaliser_evenement(registre, {"code": "EV-COST", "categorie": "medias", "variation": 0.2, "periode_effet": 3}, 3, "x", "c")


# ----------------------------------------------------------------------------------------
# M10 §4.2 : dérive des besoins, bornes
# ----------------------------------------------------------------------------------------
def test_derive_bornee(sans_marque, registre):
    psi_max = registre.valeur("m10.education_marche_max")
    for p in range(1, len(sans_marque)):
        prec, env = sans_marque[p - 1], sans_marque[p].sous_etat("env")
        for s, z in env.ideaux.items():
            assert all(1.0 <= v <= 7.0 for v in z.values())
            psi = m10.influence_acteurs(registre, s, prec.sous_etat("env").ideaux[s], prec)
            assert all(abs(v) <= psi_max + 1e-12 for v in psi.values())
            somme = sum(env.importances[s].values())
            assert somme == pytest.approx(sum(prec.sous_etat("env").importances[s].values()))
    # tendance du scénario : le raisonnement des étudiants monte
    z = [e.sous_etat("env").ideaux["etudiants"]["raisonnement"] for e in sans_marque]
    assert z[-1] > z[0]


def test_tendance_trop_forte_refusee(registre):
    r = registre.avec_surcharges({"m10.tendances_ideaux": {"etudiants": {"raisonnement": 2.0}}}, {"m10.tendances_ideaux": "test"})
    with pytest.raises(ErreurScenario):
        m10.environnement_initial(r)


def test_incident_securite(scenario, registre):
    ev = {"type": "evenement", "code": "EV-INCIDENT", "marche": "dialoq", "attributs": ["securite"], "saut_ideal": 0.3,
          "hausse_importance": 0.1, "segments": ["pme"], "periode_effet": 2}
    base = simuler_partie(scenario, registre, 1, 2)
    avec = simuler_partie(scenario, registre, 1, 2, actions_console={2: [ev]})
    z0, z1 = base[2].sous_etat("env"), avec[2].sous_etat("env")
    assert z1.ideaux["pme"]["securite"] == pytest.approx(min(7.0, z0.ideaux["pme"]["securite"] + 0.3))
    assert z1.importances["pme"]["securite"] > z0.importances["pme"]["securite"]
    assert z1.ideaux["grand_public"] == z0.ideaux["grand_public"]


# ----------------------------------------------------------------------------------------
# Événements : effets sur le marché
# ----------------------------------------------------------------------------------------
def test_generation_gpu_annoncee(scenario, registre):
    base = simuler_partie(scenario, registre, 1, 3)
    avec = simuler_partie(scenario, registre, 1, 3, actions_console={1: [{"type": "evenement", "code": "EV-GPU", "saut": 0.35,
                                                                       "periode_effet": 3}]})
    for k in ("cloud", "parc"):
        assert avec[2].sous_etat("env").prix_calcul[k] == pytest.approx(base[2].sous_etat("env").prix_calcul[k])
        assert avec[3].sous_etat("env").prix_calcul[k] == pytest.approx(base[3].sous_etat("env").prix_calcul[k] * 0.65, rel=1e-9)
    assert avec[2].sous_etat("env").prix_calcul_suivant["parc"] < base[2].sous_etat("env").prix_calcul_suivant["parc"]


def _reglementation(sanction):
    ev = {"type": "evenement", "code": "EV-REG", "marche": "dialoq", "attribut": "securite", "seuil": 6, "periode_effet": 3,
          "sanction": sanction}
    if sanction == "amende":
        ev["taux"] = 0.2
    return {1: [ev]}


def test_reglementation_exclusion(scenario, registre):
    etats = simuler_partie(scenario, registre, 1, 3, actions_console=_reglementation("exclusion"))
    port = etats[3].sous_etat("portefeuille")
    (_ident, non_conformes), = port.non_conformes.items()
    assert non_conformes and all(port.marque(b).attributs["securite"] < 6 for b in non_conformes)
    perimetre = ("pme", "grands_comptes")
    v2, v3 = etats[2].sous_etat("marche").ventes, etats[3].sous_etat("marche").ventes
    for b in non_conformes:
        assert sum(sum(v2[b].get(s, {}).values()) for s in perimetre) > 0  # avant l'entrée en vigueur
        assert sum(sum(v3[b].get(s, {}).values()) for s in perimetre) == 0  # exclue du périmètre
        assert sum(sum(v3[b].get(s, {}).values()) for s in ("grand_public", "etudiants")) > 0  # hors périmètre
    conformes = [m.id for m in port.actives() if m.marche == "dialoq" and m.id not in non_conformes]
    assert all(sum(sum(v3[b].get(s, {}).values()) for s in perimetre) > 0 for b in conformes)


def test_reglementation_amende(scenario, registre):
    base = simuler_partie(scenario, registre, 1, 3)
    etats = simuler_partie(scenario, registre, 1, 3, actions_console=_reglementation("amende"))
    port = etats[3].sous_etat("portefeuille")
    non_conformes = next(iter(port.non_conformes.values()))
    touchees = {port.marque(b).entreprise for b in non_conformes}
    for e in (2, 3):
        for f in etats[e].sous_etat("finance").comptes:
            exc = {k: v for k, v in etats[e].sous_etat("finance").comptes[f].division.items() if "exceptionnel" in k}
            exc0 = {k: v for k, v in base[e].sous_etat("finance").comptes[f].division.items() if "exceptionnel" in k}
            if e == 3 and f in touchees:
                assert sum(exc.values()) > sum(exc0.values())
            else:
                assert sum(exc.values()) == sum(exc0.values())
    # l'amende ne retire pas la marque du périmètre
    v3 = etats[3].sous_etat("marche").ventes
    assert all(sum(sum(v3[b].get(s, {}).values()) for s in ("pme", "grands_comptes")) > 0 for b in non_conformes)


def test_controle_des_prix(scenario, registre):
    d = copy.deepcopy(dict(scenario.decisions_initiales["F1"]))
    for mix in d["mix"].values():
        mix["prix"] = mix["prix"] * 1.25
    etats = simuler_partie(scenario, registre, 1, 2, {2: {"F1": d}},
                           {1: [{"type": "evenement", "code": "EV-PRIX", "hausse_max": 0.05, "duree": 1, "periode_effet": 2}]})
    prec = etats[1].decisions_appliquees["F1"].formulaires["mix"]
    for b, mix in etats[2].decisions_appliquees["F1"].formulaires["mix"].items():
        assert mix["prix"] <= prec[b]["prix"] * 1.05 + 1e-6
    assert any(e["motif"] == "controle_prix" for e in etats[2].validations["F1"].ecretages)


def test_hausse_des_couts_commerciaux(scenario, registre):
    base = simuler_partie(scenario, registre, 1, 2)
    avec = simuler_partie(scenario, registre, 1, 2, actions_console={1: [{"type": "evenement", "code": "EV-COST",
                                                                       "categorie": "commerciaux", "variation": 0.1,
                                                                       "periode_effet": 2}]})

    def fc(etats, p):
        return sum(v for f, c in etats[p].sous_etat("finance").comptes.items() for b in c.par_marque.values()
                   for k, v in b.items() if "force_commerciale" in k)

    assert fc(avec, 1) == fc(base, 1)
    assert fc(avec, 2) == pytest.approx(fc(base, 2) * 1.1, rel=1e-3)


def test_gratuit_et_conjoncture(scenario, registre):
    """EV-FREE : les ventes du segment baissent. EV-MACRO −3 points : les segments professionnels, plus
    élastiques à la conjoncture, perdent davantage que le grand public."""
    base = simuler_partie(scenario, registre, 1, 2)
    libre = simuler_partie(scenario, registre, 1, 2, actions_console={1: [{"type": "evenement", "code": "EV-FREE", "saut": 0.15,
                                                                        "segments": ["etudiants"], "periode_effet": 2}]})
    assert _ventes_segments(libre[2], "dialoq", ["etudiants"]) < _ventes_segments(base[2], "dialoq", ["etudiants"])
    y = m10.croissance_pib(registre, (), 2)
    crise = simuler_partie(scenario, registre, 1, 2, actions_console={1: [{"type": "evenement", "code": "EV-MACRO",
                                                                        "croissances": [y - 0.03], "periode_effet": 2}]})
    p0, p1 = base[2].sous_etat("demande").potentiel, crise[2].sous_etat("demande").potentiel
    baisse = {s: 1 - p1[s] / p0[s] for s in ("grand_public", "pme", "grands_comptes")}
    assert baisse["grand_public"] >= 0 and min(baisse["pme"], baisse["grands_comptes"]) > baisse["grand_public"]


def test_accelerateur_codeq(scenario, registre, sans_marque):
    avec = simuler_partie(scenario, registre, 1, 3, actions_console={2: [{"type": "evenement", "code": "EV-CODEQ", "hausse": 1.0}]})
    e0, e1 = sans_marque[2].sous_etat("demande").eveil, avec[2].sous_etat("demande").eveil
    assert all(e1[s] > e0[s] for s in CODEQ)
    assert sum(sans_marque[1].sous_etat("demande").eveil[s] for s in CODEQ) == sum(avec[1].sous_etat("demande").eveil[s] for s in CODEQ)


def test_determinisme_avec_evenements(scenario, registre):
    console = {1: [{"type": "evenement", "code": "EV-GPU", "saut": 0.3, "periode_effet": 2},
                   {"type": "evenement", "code": "EV-REG", "marche": "dialoq", "attribut": "securite", "seuil": 5, "periode_effet": 3}]}
    a = simuler_partie(scenario, registre, 3, 3, actions_console=console)
    b = simuler_partie(scenario, registre, 3, 3, actions_console=console)
    assert [e.empreinte() for e in a] == [e.empreinte() for e in b]


# ----------------------------------------------------------------------------------------
# Codeq : diffusion (M05 §4.3)
# ----------------------------------------------------------------------------------------
def test_codeq_sans_marque(sans_marque):
    """Sans offre, l'éveil progresse lentement (innovation, médias) et rien ne se vend."""
    for s in CODEQ:
        eveil = [e.sous_etat("demande").eveil[s] for e in sans_marque]
        assert all(b >= a for a, b in itertools.pairwise(eveil))
        assert eveil[-1] < 0.3
    assert all(_ventes(e) == 0 for e in sans_marque)


def test_v0_offre_de_reference(registre, scenario):
    """V0 de Codeq : une offre à l'idéal du segment, au prix idéal, connue et distribuée partout, atteint la
    pénétration de référence parmi les clients éveillés."""
    graines = Graines(1)
    env = etat_initial(scenario, registre, graines).sous_etat("env")
    for s in CODEQ:
        cible = registre.valeur("m05.penetration_reference")[s]
        v0 = v0_offre_reference(registre, graines, env, "codeq", s, cible)
        p = parametres_segment(registre, env, "codeq", s, v0, {"activation": False})
        nk = len(p.ideal)
        a = archetypes(tirer_population(graines, "codeq", s, int(registre.valeur("m01.n_archetypes")), nk), p)
        offre = Offre(marques=("ref",), perceptions=p.ideal[None, :].copy(), prix_effectif=np.array([p.prix_ideal]),
                      notoriete=np.ones(1), couverture=np.ones((1, len(canaux(registre)))), activation=np.zeros(1),
                      inertie=np.array([float(par_segment(registre, "m01.gamma_inertie", s))]))
        prob, prob0 = probabilites(a, offre, p)
        h = distribution_stationnaire(prob, prob0, p.preferences_canaux)
        assert 1.0 - float(h[:, 0].mean()) == pytest.approx(cible, abs=1e-3)


def test_courbe_en_s(diffusion):
    """Critère E10 : lancements aux tours 2 et 3, hausse annuelle des ventes maximale entre les tours 4 et 7,
    puis ralentissement (point d'inflexion)."""
    ventes = [_ventes(e) for e in diffusion]
    hausses = np.diff(ventes)
    pic = int(np.argmax(hausses)) + 1
    assert 4 <= pic <= 7, ventes
    assert hausses[pic - 1] > hausses[1] and hausses[-1] < hausses[pic - 1]
    assert ventes[-1] > 10 * ventes[3]


def test_ordre_d_adoption(diffusion):
    """Les Pionniers s'éveillent avant les Startups, qui s'éveillent avant les Équipes d'entreprise."""
    def tour(s, seuil=0.5):
        return next((e.periode for e in diffusion if e.sous_etat("demande").eveil[s] >= seuil), 99)
    assert tour("pionniers") < tour("startups") <= tour("equipes_entreprise")


def test_offre_degradee_retarde_la_diffusion(scenario, registre, diffusion):
    cher = _jouer(scenario, registre, {"F1": 2, "F2": 3}, facteur_prix=1.5)

    def pic(etats):
        return int(np.argmax(np.diff([_ventes(e) for e in etats]))) + 1

    assert pic(cher) >= pic(diffusion) + 1


def test_entree_tardive_possible_mais_plus_couteuse(scenario, registre):
    """Critère E10 : une entrée tardive sur un segment mal servi (Équipes d'entreprise) gagne des parts, mais
    moins qu'une entrée précoce au même âge de la marque."""
    precoce = _jouer(scenario, registre, {"F1": 2, "F2": 3, "F3": 3})
    tardive = _jouer(scenario, registre, {"F1": 2, "F2": 3, "F3": 6})

    def parts(etats, t0):
        return [_ventes(etats[t], "F3-C-01") / _ventes(etats[t]) for t in range(t0, len(etats))]

    p_tot, p_tard = parts(precoce, 3), parts(tardive, 6)
    assert p_tard[3] > 0.05 and all(b > a for a, b in itertools.pairwise(p_tard))
    assert p_tard[3] < p_tot[3]
    cumul = sum(_ventes(precoce[t], "F3-C-01") for t in range(3, 10)) - sum(_ventes(tardive[t], "F3-C-01") for t in range(6, 10))
    assert cumul > 0


def test_etude_des_besoins_avant_lancement(scenario, registre, sans_marque):
    """E5 sur Codeq sans marque : idéaux et importances déclarées, aucune perception (D28) ; les autres
    études de terrain sont sans objet."""
    h = m09.Historique(scenario, registre, Graines(1), sans_marque)
    e5 = m09._etude(h, "E5", "codeq", 2, False, "F1")
    assert not e5["sans_objet"] and e5["tableaux"]["perceptions"] == []
    assert {l["segment"] for l in e5["tableaux"]["ideaux"]} == set(CODEQ)
    assert m09._etude(h, "E2", "codeq", 2, False, "F1")["sans_objet"]
    assert not m09._etude(h, "E14", "codeq", 2, False, "F1")["sans_objet"]


# ----------------------------------------------------------------------------------------
# M11 : actualités et coach
# ----------------------------------------------------------------------------------------
def test_actualites_et_coach_reglementation(scenario, registre):
    etats = simuler_partie(scenario, registre, 1, 1, actions_console={1: [{"type": "evenement", "code": "EV-REG",
                                                                        "marche": "dialoq", "attribut": "securite",
                                                                        "seuil": 6, "periode_effet": 3}]})
    h = m09.Historique(scenario, registre, Graines(1), etats)
    act = m11.actualites(h, 1)["environnement"]
    assert [e["code"] for e in act["evenements"]] == ["EV-REG"]
    non_conformes = act["non_conformes"]["EV1-C0"]
    for f in ("F1", "F2", "F3", "F4"):
        messages = [m for m in m11.coach(m11.vue_equipe(h, f, 1), registre)["journalises"] if m["id"] == "CO-REG"]
        a_moi = [b for b in non_conformes if b.startswith(f + "-")]
        assert len(messages) == len(a_moi)
        assert all("tour 3" in m["texte"] for m in messages)


# ----------------------------------------------------------------------------------------
# M12 : bots sur Codeq et conformité
# ----------------------------------------------------------------------------------------
PLACES = {"F1": ("defenseur", 1), "F2": ("prospecteur", 2), "F3": ("volume", 3), "F4": ("specialiste", 4)}
REGLEMENTATION = {3: [{"type": "evenement", "code": "EV-REG", "marche": "dialoq", "attribut": "securite", "seuil": 6,
                       "periode_effet": 5}]}


@pytest.fixture(scope="module")
def parties_bots(scenario, registre):
    return {n: jouer_partie(scenario, registre, 11, 6, {f: ConfigBot(a, n, g) for f, (a, g) in PLACES.items()},
                            actions_console=REGLEMENTATION) for n in ("facile", "normal", "expert")}


def test_bots_conformes_a_la_date_d_effet(parties_bots):
    """§8 : Normal et Expert conformes à la date d'effet ; le Facile ne réagit qu'à l'entrée en vigueur."""
    for n, r in parties_bots.items():
        assert r.rejets == []
        restantes = next(iter(r.etats[5].sous_etat("portefeuille").non_conformes.values()))
        if n == "facile":
            assert restantes
        else:
            assert restantes == ()
        assert next(iter(r.etats[6].sous_etat("portefeuille").non_conformes.values())) == ()


def test_bots_entrent_sur_codeq(parties_bots):
    """Prospecteur : lancement au tour 3 au plus tard ; Défenseur : au tour 5 au plus tard (§4.3)."""
    for n in ("normal", "expert"):
        port = parties_bots[n].etats[6].sous_etat("portefeuille")
        lancements = {m.entreprise: m.periode_lancement for m in port.marques if m.marche == "codeq"}
        assert lancements.get("F2", 99) <= 3, (n, lancements)
        assert lancements.get("F1", 99) <= 5, (n, lancements)
        for e in parties_bots[n].etats[1:]:
            assert all(e.validations[f].coupes == () for f in PLACES)


# ----------------------------------------------------------------------------------------
# Rejeu : décisions appliquées après une coupe (part de recherche au-dessus du plafond)
# ----------------------------------------------------------------------------------------
def test_rejeu_apres_coupe(scenario, registre):
    d = copy.deepcopy(dict(scenario.decisions_initiales["F1"]))
    for mix in d["mix"].values():
        mix["pub"] = dict(mix["pub"], budget=mix["pub"]["budget"] * 6, part_recherche=0.5)
    etats = simuler_partie(scenario, registre, 1, 2, {2: {"F1": d}})
    plafond = registre.valeur("m03.part_recherche_max")
    assert any(m["pub"]["part_recherche"] > plafond for m in etats[2].decisions_appliquees["F1"].formulaires["mix"].values())
    h = m09.Historique(scenario, registre, Graines(1), etats)
    dec = m11.decomposition(h, "F1", 2)
    assert dec["indicateurs"]
